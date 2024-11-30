# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import asyncio

import pytest

from glimmer.common.aio.tasks import cancel_and_wait

from .restartable import Restartable


class RunFn:
    def __init__(self, *, ignore_first: bool = False):
        super().__init__()
        self.call_args = None
        self.started = asyncio.Event()
        self.can_exit = asyncio.Event()
        self.cancelled = asyncio.Event()
        self.exited = asyncio.Event()
        self.exception: Exception | None = None
        self.ignore_first = ignore_first

    def reset(self):
        self.call_args = None
        self.started.clear()
        self.can_exit.clear()
        self.cancelled.clear()
        self.exited.clear()

    async def __call__(self, *args, **kwargs):
        if self.ignore_first:
            self.ignore_first = False
            return None

        self.call_args = (args, kwargs)
        self.started.set()

        try:
            await self.can_exit.wait()

        except asyncio.CancelledError:
            self.cancelled.set()
            raise

        self.exited.set()

        if self.exception is not None:
            raise self.exception

        return 42


@pytest.mark.asyncio
async def test_initial_state():
    fn = RunFn()
    runner = Restartable(fn)

    assert not runner.is_running()

    task = asyncio.create_task(runner())
    await runner.ready()

    # The initial task should be running.
    assert runner.is_running()

    await cancel_and_wait(task)


@pytest.mark.asyncio
async def test_within_taskgroup():
    fn = RunFn()
    runner = Restartable(fn)

    assert not runner.is_running()

    async with asyncio.TaskGroup() as tg:
        task = tg.create_task(runner())

        await runner.ready()

        # Must be called so the taskgroup can exit, as Restartable is a "forever" task.
        task.cancel()


@pytest.mark.asyncio
async def test_start_and_normal_return():
    fn = RunFn(ignore_first=True)
    runner = Restartable(fn)
    task = asyncio.create_task(runner())
    await runner.ready()

    try:
        runner.restart(1, 2, three="four")
        await fn.started.wait()

        assert fn.call_args == ((1, 2), dict(three="four"))
        assert runner.is_running()

        # Allow normal exit
        fn.can_exit.set()
        await fn.exited.wait()

        # The run task shouldn't be running, but the runner should still
        # be running, as the task can be restarted
        assert not runner.is_running()
        assert not task.done()

    finally:
        await cancel_and_wait(task)


@pytest.mark.asyncio
async def test_start_and_stop():
    fn = RunFn(ignore_first=True)
    runner = Restartable(fn)
    task = asyncio.create_task(runner())
    await runner.ready()

    try:
        runner.restart(1, 2, three="four")
        await fn.started.wait()
        assert runner.is_running()

        # Run task is now waiting on can_exit. Call stop() to cause it to be cancelled.
        runner.stop()
        await fn.cancelled.wait()

        # The run task shouldn't be running, but the runner should still
        # be running, as the task can be restarted
        assert not runner.is_running()
        assert not task.done()

    finally:
        await cancel_and_wait(task)


@pytest.mark.asyncio
async def test_start_and_restart():
    fn = RunFn(ignore_first=True)
    runner = Restartable(fn)
    task = asyncio.create_task(runner())
    await runner.ready()

    try:
        runner.restart(1, 2, three="four")
        await fn.started.wait()
        assert runner.is_running()

        # Run task is now waiting on can_exit. Calling restart() should cancel it and then re-start it.
        fn.reset()
        runner.restart(128)

        # The task should've been restarted with the new arguments
        await fn.started.wait()
        assert fn.call_args == ((128,), {})
        assert runner.is_running()

    finally:
        await cancel_and_wait(task)


@pytest.mark.asyncio
async def test_start_and_throws_exception():
    fn = RunFn(ignore_first=True)
    runner = Restartable(fn)
    task = asyncio.create_task(runner())
    await runner.ready()

    runner.restart(1, 2, three="four")
    await fn.started.wait()

    # Exit with an exception
    fn.exception = RuntimeError()
    fn.can_exit.set()
    await fn.exited.wait()

    # The run task shouldn't be running, as the exception should terminate it.
    assert not runner.is_running()

    # The task itself should fail with an exception group containing the thrown
    # error.
    with pytest.raises(ExceptionGroup) as err:
        await task

    assert err.group_contains(RuntimeError)
