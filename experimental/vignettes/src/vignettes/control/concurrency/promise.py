# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import asyncio
import enum
import threading
from collections.abc import Callable, Generator
from typing import Any

from vignettes.common import log

"""Promises for asynchronous work in a separate thread.

This is intentionally different from asyncio.Future and concurrent.futures.Future
because it's intended to be specifically used for our thread-based concurrency
primitives. It's also intentionally modeled after JavaScript's Promise.

References:
- https://github.com/klahnakoski/mo-threads/blob/dev/mo_threads/signals.py
- https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Promise
"""


class _PromiseState(enum.Enum):
    PENDING = 0
    FULFILLED = 1
    REJECTED = 2
    CANCELLED = 3


class Promise[T: Any]:
    """Represents the eventual result (or failure) of an asynchronous task.

    Promises allow tracking, waiting for, and getting the result of a task that
    is handled by different, concurrent thread. Promises can be in one of four
    states:

    - Pending, meaning that the task has not finished.
    - Resolved, meaning that the task completed without error.
    - Rejected, meaning that the task failed with an error.
    - Cancelled, meaning that the holder of the promise signaled that the task
        should be abandoned.

    Resolved, rejected, and cancelled are all considered "settled" states. A
    promise can only transition from pending to settled, never back to pending.
    An InvalidStateError will be raised if you try to resolve or reject a
    promise that's already been completed.

    This class is intentionally threadsafe.
    """

    __slots__ = ["_state", "_value", "_lock", "_settled_event", "_callbacks", "__weakref__"]

    def __init__(self):
        self._state: _PromiseState = _PromiseState.PENDING
        self._value: Any = None
        self._lock = threading.Lock()
        self._settled_event = threading.Event()
        self._callbacks: list[Callable[["Promise"], None]] = []

    @property
    def settled(self) -> bool:
        return self.rejected or self.fulfilled

    @property
    def rejected(self) -> bool:
        return self._state == _PromiseState.REJECTED

    @property
    def fulfilled(self) -> bool:
        return self._state == _PromiseState.FULFILLED

    @property
    def cancelled(self) -> bool:
        return self._state == _PromiseState.CANCELLED

    def resolve(self, value: Any):
        self._settle(_PromiseState.FULFILLED, value)

    def reject(self, value: Any):
        self._settle(_PromiseState.REJECTED, value)

    def cancel(self, reason: str | None = None) -> bool:
        """Cancels the promise.

        If this promise has already been settled then this will return False.
        Otherwise, it'll reject the promise with a CancelledError().
        """
        with self._lock:
            if self.settled:
                return False

            self._settle(_PromiseState.CANCELLED, CancelledError(reason))

            return True

    def _settle(self, state: _PromiseState, value: Any):
        with self._lock:
            if self._state == _PromiseState.CANCELLED:
                return

            if self._state != _PromiseState.PENDING:
                msg = "Can not settle a promise that's already settled."
                raise InvalidStateError(msg)

            self._state = state
            self._value = value
            self._settled_event.set()

        self._call_done_callbacks()

    def result(self, timeout: float | None = None) -> T:
        """Waits for the promise to finish and returns (or raises) the result."""
        settled = self._settled_event.wait(timeout=timeout)

        if not settled:
            raise TimeoutError()

        if self.fulfilled:
            return self._value

        if self.rejected or self.cancelled:
            raise self._value

        raise InvalidStateError()

    def add_settled_callback(self, fn: Callable[["Promise"], None]):
        with self._lock:
            if self.settled:
                self._call_single_callback(fn)
            else:
                self._callbacks.append(fn)

    def _call_single_callback(self, fn: Callable[["Promise"], None]):
        try:
            fn(self)
        except Exception as exc:  # noqa: BLE001
            log(f"Exception while invoking callbacks: {exc!r}")

    def _call_done_callbacks(self):
        for fn in self._callbacks:
            self._call_single_callback(fn)

        self._callbacks = None  # type: ignore

    def chain_future(self, dst: asyncio.Future):
        """Chains this Promise to an asyncio.Future, so that when this promise
        is settled the Future is also resolved."""

        dst_loop = dst.get_loop()

        def set_dst_state():
            if dst.cancelled():
                return
            if self.rejected:
                dst.set_exception(self._value)
            if self.fulfilled:
                dst.set_result(self._value)

        def call_set_dst_state(_):
            if dst_loop.is_closed():
                return
            dst_loop.call_soon_threadsafe(set_dst_state)

        self.add_settled_callback(call_set_dst_state)

    def __await__(self) -> Generator[Any, None, T]:
        """Allows for async code to use a Promise in the same way as a Future."""
        loop = asyncio.get_running_loop()
        future: asyncio.Future[T] = loop.create_future()
        self.chain_future(future)
        return future.__await__()

    def __repr__(self):
        return f"<{self.__class__.__name__} at {id(self):x} state={self._state.name} value={self._value:!r}>"


class CancelledError(Exception):
    """The promise was cancelled."""


class InvalidStateError(Exception):
    """The given operation isn't valid in this state."""
