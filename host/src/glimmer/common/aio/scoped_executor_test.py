# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
import concurrent.futures
import threading

import pytest

from .scoped_executor import scoped_executor, to_thread


@pytest.fixture(autouse=True)
def check_thread_count():
    initial_thread_count = threading.active_count()
    yield
    assert threading.active_count() == initial_thread_count


@pytest.mark.asyncio
async def test_basic():
    async with scoped_executor() as executor:
        result = await to_thread(executor, lambda: 1 + 1)
        assert result == 2


@pytest.mark.asyncio
async def test_basic_cancellation():
    loop = asyncio.get_running_loop()
    started = asyncio.Event()

    async def taskfn():
        async with scoped_executor():
            # Note we don't actually *use* the executor, but it should still have to wait for shutdown logic on
            # worker threads.
            started.set()
            await asyncio.sleep(10)

    task = loop.create_task(taskfn())
    await started.wait()

    task.cancel()

    with pytest.raises(asyncio.CancelledError):
        await task

    # check_thread_count will ensure that we don't have any leaked threads after cancellation and shutdown


@pytest.mark.asyncio
async def test_graceful_exit():
    # This one is bit convoluted, but the idea to test that if we have a pending task that is still running when we exit
    # the context, it will be allowed to complete.
    loop = asyncio.get_running_loop()
    started = threading.Event()
    can_exit = threading.Event()
    executor_exited_cleanly = threading.Event()
    threadfutfut: asyncio.Future[concurrent.futures.Future] = loop.create_future()

    def threadfn():
        started.set()
        can_exit.wait()

    async def taskfn():
        async with scoped_executor() as executor:
            # Schedule a task that will still be running when we exit the context, but should be allowed to complete
            # since we're not cancelling.
            threadfut = executor.submit(threadfn)
            started.wait()
            threadfutfut.set_result(threadfut)

            # At this point, the threadfn should be running and waiting on can_exit.
        # And at his point, all outstanding tasks should be done.
        executor_exited_cleanly.set()

    async with asyncio.TaskGroup() as tg:
        task = tg.create_task(taskfn())
        threadfut = await threadfutfut

        # At this point, the task should be trying to exit the executor context while threadfn is waiting on can_exit.
        # The executor should wait for threadfn to complete before fully shutting down.

        assert not threadfut.done(), "threadfn should not have completed yet"
        assert not task.done(), "task should not have completed before we allow it to exit the context"

        can_exit.set()

        # The threadfn should now be able to exit.
        await asyncio.wrap_future(threadfut)

        # The task should now be able to exit and complete.
        await task

        # and it should've exited cleanly
        assert executor_exited_cleanly.is_set()
