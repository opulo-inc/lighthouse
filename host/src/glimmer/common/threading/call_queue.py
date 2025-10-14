# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import contextvars
import queue
import threading
import time
from collections.abc import Callable
from contextvars import Context
from dataclasses import dataclass, field
from typing import Any

from .promise import Promise

type QueuedCallFn = Callable[[], Any]


@dataclass(frozen=True, slots=True, kw_only=True)
class QueuedCall:
    fn: QueuedCallFn
    context: Context = field(default_factory=contextvars.copy_context)
    promise: Promise = field(init=False, default_factory=Promise)

    @property
    def cancelled(self) -> bool:
        return self.promise.cancelled

    def cancel(self, reason: str | None = None) -> bool:
        return self.promise.cancel(reason)

    def run(self) -> Promise[Any]:
        promise = self.promise
        if promise.settled:
            return promise

        fn = self.fn
        context = self.context
        self = None  # break reference cycles  # noqa: PLW0642

        try:
            result = context.run(fn)
        except BaseException as err:
            promise.reject(err)
            # These exceptions are special and should be re-raised to stop the program.
            if isinstance(err, SystemExit | KeyboardInterrupt | MemoryError):
                raise
        else:
            # If the promise was already settled, we do not change its state.
            # This can happen if the call was cancelled while it was running.
            if not promise.settled:
                promise.resolve(result)

        return promise


@dataclass(frozen=True, slots=True, kw_only=True)
class CallQueue:
    Empty = queue.Empty
    ShutDown = queue.ShutDown

    @dataclass(slots=True)
    class Statistics:
        queued_items: int = 0
        dequeued_items: int = 0
        dequeued_items_after_shutdown: int = 0
        dequeued_items_after_terminate: int = 0
        rejected_items: int = 0
        discarded_items: int = 0
        was_shutdown: bool = False
        was_terminated: bool = False
        was_waited: bool = False

    @dataclass(frozen=True, slots=True, kw_only=True, order=True)
    class _PriorizedItem:
        priority: int
        item: QueuedCall = field(compare=False)

    statistics: Statistics = field(init=False, repr=True, default_factory=Statistics)

    _queue: queue.PriorityQueue[_PriorizedItem] = field(init=False, repr=False, default_factory=queue.PriorityQueue)
    _is_terminated: threading.Event = field(init=False, repr=False, default_factory=threading.Event)

    @property
    def is_empty(self) -> bool:
        return self._queue.empty()

    @property
    def is_shutdown(self) -> bool:
        return self._queue.is_shutdown

    @property
    def is_terminated(self) -> bool:
        return self._is_terminated.is_set()

    def put(self, item: QueuedCall) -> QueuedCall:
        self._put(item=item)
        return item

    def put_at_front(self, item: QueuedCall) -> None:
        self._put(item=item, priority=-time.monotonic_ns())

    def _put(self, *, item: QueuedCall, priority: int | None = None) -> None:
        if priority is None:
            priority = time.monotonic_ns()

        try:
            self._queue.put_nowait(self._PriorizedItem(priority=priority, item=item))

        except (self.Empty, self.ShutDown):
            item.cancel("call queue closed")
            self.statistics.rejected_items += 1
            raise

        else:
            self.statistics.queued_items += 1

    def get(self, *, block: bool = True, timeout: float | None = None) -> QueuedCall:
        if self.is_terminated:
            raise self.ShutDown()

        prioritized_item = self._queue.get(block=block, timeout=timeout)
        self._queue.task_done()

        self.statistics.dequeued_items += 1

        if self.is_shutdown:
            self.statistics.dequeued_items_after_shutdown += 1

        # It's possible that the queue was terminated while we were blocking on an item and therefore we have an item
        # that now needs to be discarded.
        if self.is_terminated:
            self.statistics.dequeued_items_after_terminate += 1
            self._discard(prioritized_item.item)
            raise self.ShutDown()

        return prioritized_item.item

    def stream(self, *, block: bool = True, timeout: float | None = None):
        """Generator that yields items from the queue until it is empty or shutdown."""
        try:
            while True:
                yield self.get(block=block, timeout=timeout)
        except (self.Empty, self.ShutDown):
            return

    def shutdown(self):
        """Requests the queue to stop after processing all outstanding items. New items are not accepted."""
        self.statistics.was_shutdown = True
        self._queue.shutdown()

    def shutdown_and_wait(self):
        """Same as shutdown, but calls `wait()` to wait for all work to finish."""
        self.shutdown()
        self.wait()

    def terminate(self):
        """Similar to shutdown(), but cancels all outstanding items. New items are not accepted."""
        self.statistics.was_terminated = True

        self._is_terminated.set()
        self._queue.shutdown()

        remainder = _drain_queue(self._queue)
        for remaining in remainder:
            self._discard(remaining.item)

    def terminate_and_wait(self):
        """Same as `terminate()`, but also calls `wait()` to wait for the queue to completely shutdown."""
        self.terminate()
        self.wait()

    def wait(self):
        """Wait for the queue to finish processing tasks."""
        self.statistics.was_waited = True
        self._queue.join()

    def _discard(self, item: QueuedCall):
        item.cancel("call queue terminated")
        self.statistics.discarded_items += 1


def _drain_queue[T](q: queue.Queue[T]) -> list[T]:
    items = []
    while True:
        try:
            item = q.get_nowait()
            q.task_done()
            items.append(item)
        except (queue.Empty, queue.ShutDown):
            break
    return items
