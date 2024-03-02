# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import asyncio
import threading
from unittest import mock

import pytest

from glimmer.aio.runner_thread import RunnerThread


def test_basic():
    t = RunnerThread()

    async def task(arg):
        await asyncio.sleep(0)
        return arg

    t.start(task, 42)
    result = t.result()

    assert result == 42

    t.stop()

    assert t.thread is None


def test_basic_exception():
    t = RunnerThread()

    async def task():
        await asyncio.sleep(0)
        raise RuntimeError()

    t.start(task)

    with pytest.raises(RuntimeError):
        t.result()

    t.stop()


def test_cancels_main_task():
    t = RunnerThread()
    ev = threading.Event()

    async def task():
        ev.set()
        await asyncio.sleep(10)
        return 123

    t.start(task)
    ev.wait()
    t.stop()

    with pytest.raises(asyncio.CancelledError):
        assert t.result()


def test_cancels_hanging_tasks():
    t = RunnerThread()
    lo_task = None

    async def leftover():
        await asyncio.sleep(10)

    async def task():
        nonlocal lo_task
        lo_task = asyncio.create_task(leftover())
        return 123

    t.start(task)

    result = t.result()

    assert result == 123

    assert lo_task is not None
    assert lo_task.cancelled()

    t.stop()


def test_cancels_asycngens():
    spinner = None
    lazyboy = None

    class FancyExitError(Exception):
        pass

    async def fidget():
        while True:
            yield 1
            await asyncio.sleep(1)

    async def spin():
        nonlocal spinner
        spinner = fidget()
        try:
            async for _ in spinner:
                pass
        except asyncio.CancelledError:
            # Force exception during cancellation
            _ = 1 / 0

    async def main():
        loop = asyncio.get_running_loop()
        loop.call_exception_handler = mock.Mock()

        nonlocal lazyboy
        lazyboy = asyncio.create_task(spin())

        raise FancyExitError

    with pytest.raises(FancyExitError):
        asyncio.run(main())

    assert lazyboy.done()  # type: ignore
    assert spinner.ag_frame is None  # type: ignore
    assert spinner.ag_running is False  # type: ignore
