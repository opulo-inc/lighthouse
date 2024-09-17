# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import asyncio

import pytest

from .restartable_task import RestartableTask


@pytest.mark.asyncio
async def test_basics():
    started = asyncio.Event()
    can_exit = asyncio.Event()
    call_args = []

    async def task_fn(*args, **kwargs):
        call_args[:] = [args, kwargs]
        started.set()
        _ = await can_exit.wait()
        return 42

    task = RestartableTask(task_fn)
    assert not task.is_running()

    # Test first start
    task.restart(1, 2, three="four")
    _ = await started.wait()

    assert task.is_running()
    assert call_args == [(1, 2), dict(three="four")]

    # Test restarting the task with new arguments
    original_task = task._run_task  # type: ignore[reportPrivateUsage]
    assert original_task is not None

    started.clear()
    task.restart(42)
    _ = await started.wait()

    assert original_task.cancelled()
    assert original_task.done()
    assert task.is_running()
    assert call_args == [(42,), dict()]

    # Test stopping
    assert task.cancel()

    with pytest.raises(asyncio.CancelledError):
        await task.run()

    assert not task.is_running()


@pytest.mark.asyncio
async def test_exceptions():
    started = asyncio.Event()
    can_exit = asyncio.Event()

    async def task_fn():
        started.set()
        _ = await can_exit.wait()
        raise RuntimeError()

    task = RestartableTask(task_fn)

    task.restart()
    _ = await started.wait()
    assert task.is_running()

    can_exit.set()

    with pytest.raises(RuntimeError):
        await task.run()


@pytest.mark.asyncio
async def test_cancel():
    started = asyncio.Event()
    did_cancel = asyncio.Event()

    async def task_fn():
        started.set()
        try:
            await asyncio.sleep(100)
        except asyncio.CancelledError:
            did_cancel.set()
            raise

    task = RestartableTask(task_fn)
    wrapped = asyncio.create_task(task.run())

    task.restart()
    _ = await started.wait()
    assert task.is_running()
    assert not wrapped.done()

    assert wrapped.cancel()

    assert await did_cancel.wait()


@pytest.mark.asyncio
async def test_concurrency():
    pass
