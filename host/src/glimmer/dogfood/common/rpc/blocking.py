# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
import contextlib
import functools
from collections import deque
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Protocol, TypeIs, cast, override

from ulid import ULID

from glimmer.common import background, jsonrpc
from glimmer.common.aio.types import AsyncFunction, is_async_function
from glimmer.common.events import Emitter
from glimmer.common.time_ext import time_ms


def is_blocking(fn: jsonrpc.MethodFn) -> TypeIs[jsonrpc.AsyncMethodFn]:
    return not is_async_function(fn)


@dataclass(repr=False, slots=True)
class Tracker:
    """A simple tracker for (long running), blocking RPC calls."""

    max_completed_len: int = 2

    on_started: Emitter[Span] = field(init=False, default_factory=Emitter)
    on_completed: Emitter[Span] = field(init=False, default_factory=Emitter)

    _pending: dict[ULID, Span] = field(default_factory=dict, init=False)
    _completed: deque[Span] = field(init=False)
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock, init=False)

    def __post_init__(self):
        self._completed = deque(maxlen=self.max_completed_len)

    @property
    def pending(self) -> Sequence[Span]:
        return list(self._pending.values())

    @property
    def last_pending(self) -> Span | None:
        try:
            return next(reversed(self._pending.values()))
        except StopIteration:
            return None

    @property
    def completed(self) -> Sequence[Span]:
        return list(self._completed)

    @property
    def last_completed(self) -> Span | None:
        try:
            return self._completed[-1]
        except IndexError:
            return None

    def wrap[T: AsyncFunction](self, fn: T, name: str) -> T:
        @functools.wraps(fn)
        async def wrapper(*args, **kwargs):
            async with self.track(name):
                return await fn(*args, **kwargs)

        return cast(T, wrapper)

    @contextlib.asynccontextmanager
    async def track(self, name: str):
        call = Span(
            name=name,
        )

        async with self._lock:
            self._pending[call.ulid] = call

        self.on_started.emit(call)

        try:
            yield
        finally:
            call.finished_ms = time_ms()

            async with self._lock:
                self._pending.pop(call.ulid)
                self._completed.append(call)

            self.on_completed.emit(call)


# TODO: Replace with Timespan?
@dataclass(slots=True, kw_only=True)
class Span:
    name: str
    ulid: ULID = field(default_factory=ULID)
    finished_ms: int | None = None

    @property
    def started_ms(self) -> int:
        return self.ulid.milliseconds

    @property
    def duration_ms(self) -> int:
        finished = self.finished_ms or time_ms()
        return finished - self.started_ms


class IPortal(Protocol):
    """Used by `Core` to run blocking methods so that they can be safely called from the async RPC server.
    The wrapper is also responsible for tracking long-running calls (see `Tracker`) so that the service can inform
    clients when it's busy."""

    tracker: Tracker

    def wrap(self, fn: jsonrpc.SyncMethodFn, name: str | None = None) -> jsonrpc.AsyncMethodFn: ...


@dataclass(repr=False, slots=True)
class Portal(IPortal):
    """An `IPortal` that uses a `Scheduler` to run blocking methods in a separate thread, allowing the RPC
    server to respond to async methods and notifications while blocking methods are running."""

    scheduler: background.Scheduler
    tracker: Tracker = field(default_factory=Tracker, init=False)

    @override
    def wrap(self, fn: jsonrpc.SyncMethodFn, name: str | None = None) -> jsonrpc.AsyncMethodFn:
        wrapped = self.scheduler.wrap(fn)
        wrapped_tracked = self.tracker.wrap(wrapped, name or fn.__name__)
        return wrapped_tracked


@dataclass(repr=False, slots=True)
class PortalStub(IPortal):
    """A stub `IPortal` that doesn't actually run methods in a separate thread, useful for tests."""

    tracker: Tracker = field(default_factory=Tracker, init=False)

    @override
    def wrap(self, fn: jsonrpc.SyncMethodFn, name: str | None = None) -> jsonrpc.AsyncMethodFn:
        @functools.wraps(fn)
        async def wrapper(*args, **kwargs):
            return fn(*args, **kwargs)

        return wrapper
