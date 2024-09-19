# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import asyncio

import pytest

from .restartable import Restartable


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

    runner = Restartable(task_fn)
    assert not runner.is_running()

    task = asyncio.create_task(runner())
    await runner.ready()

    # Test first start
    await runner.restart(1, 2, three="four")
    _ = await started.wait()

    assert runner.is_running()
    assert call_args == [(1, 2), dict(three="four")]

    # Test restarting the task with new arguments
    run_task = runner._run_task  # type: ignore[reportPrivateUsage]
    assert run_task is not None

    started.clear()
    await runner.restart(42)
    _ = await started.wait()

    assert run_task.cancelled()
    assert run_task.done()
    assert runner.is_running()
    assert call_args == [(42,), dict()]

    # Test stopping
    assert task.cancel()

    with pytest.raises(asyncio.CancelledError):
        await task

    assert not runner.is_running()


@pytest.mark.asyncio
async def test_exceptions():
    started = asyncio.Event()
    can_exit = asyncio.Event()

    async def task_fn():
        started.set()
        _ = await can_exit.wait()
        raise RuntimeError()

    runner = Restartable(task_fn)
    task = asyncio.create_task(runner())
    await runner.ready()

    await runner.restart()
    _ = await started.wait()
    assert runner.is_running()

    can_exit.set()

    with pytest.raises(ExceptionGroup) as exc:
        await task

    assert exc.group_contains(RuntimeError)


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

    runner = Restartable(task_fn)
    task = asyncio.create_task(runner())
    await runner.ready()

    await runner.restart()
    _ = await started.wait()
    assert runner.is_running()
    assert not task.done()

    assert task.cancel()

    assert await did_cancel.wait()
