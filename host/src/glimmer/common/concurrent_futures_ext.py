# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
import concurrent.futures
import threading
from collections.abc import Callable
from dataclasses import dataclass, field

from glimmer.common import logging


def shutdown_executor(
    executor: concurrent.futures.Executor,
    *,
    timeout: float = 1,
    cancel_futures: bool = False,
    cancel_futures_on_timeout: bool = False,
):
    """Shuts down an `Executor` with a timeout.

    This is similar to the same logic used by `asyncio` to shutdown its default executor. If the executor does not
    shut down within the timeout, a warning is logged.

    Refs:
    - asyncio/base_events.py::BaseEventLoop.shutdown_default_executor
    """

    machine = _ExecutorShutdown(
        executor=executor,
        timeout=timeout,
        cancel_futures=cancel_futures,
    )

    machine.handle_start()

    if machine.handle_finished():
        machine.log.info("executor shut down successfully")
        return

    machine.log.warn(f"executor did not shut down after {timeout} seconds")

    machine.handle_timed_out(cancel_futures=cancel_futures_on_timeout)


async def async_shutdown_executor(
    executor: concurrent.futures.Executor,
    *,
    timeout: float = 1,  # noqa: ASYNC109
    cancel_futures: bool = False,
    cancel_futures_on_timeout: bool = False,
):
    """Like `shutdown_executor`, but works with asyncio."""
    loop = asyncio.get_running_loop()

    future = loop.create_future()

    def resolve(err: Exception | None = None):
        if future.done():
            return
        if err is not None:
            future.set_exception(err)
        else:
            future.set_result(None)

    def callback(err: Exception | None = None):
        if loop.is_closed() or future.cancelled():
            return
        loop.call_soon_threadsafe(resolve, err)

    machine = _ExecutorShutdown(
        executor=executor,
        timeout=timeout,
        cancel_futures=cancel_futures,
        callback=callback,
    )

    machine.handle_start()

    try:
        async with asyncio.timeout(timeout):
            await future

    except TimeoutError:
        machine.handle_timed_out(cancel_futures=cancel_futures_on_timeout)

    except asyncio.CancelledError:
        machine.handle_cancelled()
        raise

    else:
        # The thread should have finished, so this should **not** block.
        machine.handle_finished()


@dataclass(slots=True, kw_only=True, repr=False)
class _ExecutorShutdown:
    executor: concurrent.futures.Executor
    cancel_futures: bool = False
    timeout: float
    callback: Callable[[Exception | None], None] | None = None

    log: logging.Logger = field(init=False)
    waiter: threading.Thread = field(init=False)

    def __post_init__(self):
        self.log = logging.named("shutdown_executor", executor=f"{id(self.executor):0x}")
        self.waiter = threading.Thread(target=self._waiter)

    def handle_start(self):
        self.log.debug(f"shutting down executor, waiting up to {self.timeout} seconds...")
        self.waiter.start()

    def handle_finished(self) -> bool:
        self.waiter.join(timeout=self.timeout)
        self.log.info("executor shut down successfully")
        return not self.waiter.is_alive()

    def handle_timed_out(self, *, cancel_futures: bool):
        self.log.warn(f"shutdown timed out after {self.timeout} seconds, cleaning up")
        # Invoke shutdown here as well, but don't wait. This will at least give it a chance to clean up resources.
        self.executor.shutdown(wait=False, cancel_futures=self.cancel_futures or cancel_futures)

    def handle_cancelled(self):
        self.log.warn("received cancellation while waiting for shutdown, cleaning up")
        self.executor.shutdown(wait=False, cancel_futures=True)

    def _waiter(self):
        try:
            self.executor.shutdown(wait=True, cancel_futures=self.cancel_futures)
            if self.callback:
                self.callback(None)
        except Exception as err:  # noqa: BLE001
            if self.callback:
                self.callback(err)
