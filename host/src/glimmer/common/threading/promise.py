# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import asyncio
import concurrent.futures
import enum
import threading
from collections.abc import Callable, Generator
from typing import Any, Self, override

from glimmer.common import logging

"""Promises for asynchronous work in a separate thread.

This is intentionally different from asyncio.Future and concurrent.futures.Future
because it's intended to be specifically used for our thread-based concurrency
primitives. It's also intentionally modeled after JavaScript's Promise.

References:
- https://github.com/klahnakoski/mo-threads/blob/dev/mo_threads/signals.py
- https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Promise
"""


type _FutureLike = asyncio.Future | concurrent.futures.Future


class _PromiseState(enum.Enum):
    PENDING = 0
    FULFILLED = 1
    REJECTED = 2
    CANCELLED = 3


_raise_on_callback_errors = False


def enable_raise_on_callback_errors():
    global _raise_on_callback_errors  # noqa: PLW0603
    _raise_on_callback_errors = True


def disable_raise_on_callback_errors():
    global _raise_on_callback_errors  # noqa: PLW0603
    _raise_on_callback_errors = False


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

    __slots__ = [
        "__weakref__",  # pyright: ignore[reportUninitializedInstanceVariable]
        "_callbacks",
        "_cond",
        "_state",
        "_track_unhandled_rejection",
        "_value",
        "_was_observed",
    ]

    def __init__(self):
        super().__init__()
        self._was_observed = False
        self._track_unhandled_rejection = False
        self._state: _PromiseState = _PromiseState.PENDING
        self._value: Any = None
        self._cond = threading.Condition()
        self._callbacks: list[Callable[[Promise], None]] = []

    def trace_unhandled_rejection(self):
        self._track_unhandled_rejection = True
        # Handle case where the promise was already rejected
        if self.rejected and not self._was_observed:
            self._log_unhandled_rejection()

    @property
    def pending(self) -> bool:
        return self._state == _PromiseState.PENDING

    @property
    def settled(self) -> bool:
        return not self.pending

    @property
    def rejected(self) -> bool:
        return self._state == _PromiseState.REJECTED

    @property
    def fulfilled(self) -> bool:
        return self._state == _PromiseState.FULFILLED

    @property
    def cancelled(self) -> bool:
        return self._state == _PromiseState.CANCELLED

    @property
    def cancel_reason(self) -> str | None:
        if not self.cancelled:
            return None
        err = self.error
        if not isinstance(err, CancelledError) or not err.args:
            return None
        return err.args[0]

    def resolve(self, value: Any):
        with self._cond:
            self._settle(_PromiseState.FULFILLED, value)
        self._call_done_callbacks()

    def reject(self, value: Any):
        with self._cond:
            self._settle(_PromiseState.REJECTED, value)

        self._call_done_callbacks()

        if self._track_unhandled_rejection and not self._was_observed:
            self._log_unhandled_rejection()

    def _log_unhandled_rejection(self):
        logging.exception("unhandled promise rejection", self._value, prefix="thread.promise")

    def cancel(self, reason: str | None = None) -> bool:
        """Cancels the promise.

        If this promise has already been settled then this will return False.
        Otherwise, it'll reject the promise with a CancelledError().
        """
        with self._cond:
            if self.settled:
                return False

            self._settle(_PromiseState.CANCELLED, CancelledError(reason))

        self._call_done_callbacks()

        return True

    def _settle(self, state: _PromiseState, value: Any):
        if self._state != _PromiseState.PENDING:
            msg = f"Can not settle a promise that's already settled, state={self._state.name}"
            raise InvalidStateError(msg)

        self._state = state
        self._value = value
        self._cond.notify_all()

    def result(self, timeout: float | None = None) -> T:
        """Waits for the promise to finish and returns (or raises) the result.

        Raises TimeoutError if the result is not ready within the given timeout.
        """
        self._was_observed = True

        with self._cond:
            if not self.settled:
                notified: bool = self._cond.wait(timeout=timeout)
                if not notified:
                    raise TimeoutError()

        if self.fulfilled:
            return self._value

        if self.rejected or self.cancelled:
            raise self._value

        msg = f"Unexpected state: {self._state!r}"
        raise InvalidStateError(msg)

    @property
    def value(self) -> Any:
        return self._value

    @property
    def error(self) -> Exception | None:
        if self.rejected or self.cancelled:
            return self.value
        return None

    def add_settled_callback(self, fn: Callable[["Promise"], None]):
        self._was_observed = True
        with self._cond:
            if self.settled:
                self._call_single_callback(fn)
            else:
                self._callbacks.append(fn)

    def _call_single_callback(self, fn: Callable[["Promise"], None]):
        try:
            fn(self)
        except Exception:
            logging.exception("exception while invoking callback", fn=fn)
            if _raise_on_callback_errors:
                raise

    def _call_done_callbacks(self):
        if not self._callbacks:
            return

        for fn in self._callbacks:
            self._call_single_callback(fn)

        self._callbacks = None  # type: ignore

    def chain_future(self, dst: asyncio.Future):
        """Chains this Promise to an asyncio.Future, so that when this promise
        is settled the future is also resolved. Also handles cancelling this
        promise if the destination future is cancelled."""

        dst_loop = dst.get_loop()

        def set_dst_state():
            if dst.cancelled():
                return
            if self.cancelled:
                _ = dst.cancel()
            elif self.rejected:
                dst.set_exception(self._value)
            elif self.fulfilled:
                dst.set_result(self._value)

        def call_set_dst_state(_):
            if dst_loop.is_closed():
                return
            _ = dst_loop.call_soon_threadsafe(set_dst_state)

        def maybe_cancel(_):
            if dst.cancelled():
                _ = self.cancel()

        self.add_settled_callback(call_set_dst_state)
        dst.add_done_callback(maybe_cancel)

    def __await__(self) -> Generator[Any, None, T]:
        """Allows for async code to use a Promise in the same way as a Future."""
        loop = asyncio.get_running_loop()
        future: asyncio.Future[T] = loop.create_future()
        self.chain_future(future)
        return future.__await__()

    @override
    def __repr__(self):
        return f"<{self.__class__.__name__} #{id(self):x} state={self._state.name} value={self._value!r}>"

    @classmethod
    def from_value(cls, value: T | Self) -> Self:
        """Returns a resolved Promise from the given value. If value is a promise, returns as-is.
        Similar to JavaScript's Promise.resolve()."""
        if isinstance(value, cls):
            return value

        p = cls()
        p.resolve(value)
        return p

    @classmethod
    def from_error(cls, value: Exception | Self) -> Self:
        """Returns a rejected Promise from the given value. If value is a promise, returns as-is.
        Similar to JavaScript's Promise.resolve()."""
        if isinstance(value, cls):
            return value

        p = cls()
        p.reject(value)
        return p

    @classmethod
    def from_callable[**P](cls, fn: Callable[P, T], *args: P.args, **kwargs: P.kwargs) -> Self:
        """Invokes a callable and wraps its result in Promise.
        Similar to JavaScript's Promise.try()."""
        p = cls()

        try:
            result = fn(*args, **kwargs)
            p.resolve(result)
        except Exception as e:  # noqa: BLE001
            p.reject(e)

        return p

    @classmethod
    def from_future(cls, src: _FutureLike) -> Self:
        dst = cls()

        def handle_done(src: _FutureLike):
            if dst.cancelled:
                return

            if src.cancelled():
                _ = dst.cancel()
            elif src.exception():
                dst.reject(src.exception())
            else:
                dst.resolve(src.result())

        # shortcut: if the future is already done, invoke handle_done synchronously, since add_done_callback() will
        # actually schedule the handle_done with call_soon()
        if src.done():
            handle_done(src)
            return dst

        src.add_done_callback(handle_done)
        return dst

    @classmethod
    def all_settled(cls, *promises):
        """Returns a promise that fulfills when all given promises settle. The
        result is a list of the promises, which can then be checked for
        resolution or rejection."""
        promises = list(promises)
        r = Promise()

        # Early out- empty list of promises
        if not promises:
            r.resolve(promises)
            return r

        # Optimization: all promises already settled
        if all(p.settled for p in promises):
            r.resolve(promises)
            return r

        remaining = set(promises)

        def _settle(p):
            if r.cancelled:
                return

            remaining.discard(p)

            if not remaining:
                r.resolve(promises)

        for p in promises:
            p.add_settled_callback(_settle)

        return r

    @classmethod
    def all(cls, *promises):
        """Returns a promise that fulfills when *all* given promises fulfill, or
        rejects when the *first* of the given promises reject or cancel.

        When resolved, the value is a list of the values of all promises.
        When rejected, the value is the first error encountered by any of the
        promises.
        """

        # Early out - single promise
        if len(promises) == 1:
            return promises[0]

        r = Promise()

        # Early out- empty list of promises
        if not promises:
            r.resolve([])
            return r

        remaining = set(promises)

        def _settle(p) -> None:
            if r.settled:
                return

            if p.rejected:
                r.reject(p.value)
                return
            if p.cancelled:
                _ = r.cancel(p.value)
                return

            remaining.discard(p)

            if not remaining:
                r.resolve([p.value for p in promises])

        for p in promises:
            p.add_settled_callback(_settle)
            # Optimization: if any promise immediately invokes the callback and
            # settles the return promise, we can exit.
            if r.settled:
                break

        return r

    @classmethod
    def race(cls, *promises):
        """Returns a promise that settles when the first of the two promises resolve."""
        # Early out - single promise
        if len(promises) == 1:
            return promises[0]

        r = Promise()

        # Early out- empty list of promises
        if not promises:
            r.resolve(None)
            return r

        def _settle(p: Promise) -> None:
            if r.settled:
                return

            if p.fulfilled:
                r.resolve(p.value)
            if p.rejected:
                r.reject(p.value)
            if p.cancelled:
                _ = r.cancel(p.value)

        for p in promises:
            p.add_settled_callback(_settle)
            # Optimization: if any promise immediately invokes the callback and
            # settles the return promise, we can exit.
            if r.settled:
                break

        return r


class CancelledError(Exception):
    """The promise was cancelled."""


class InvalidStateError(Exception):
    """The given operation isn't valid in this state."""
