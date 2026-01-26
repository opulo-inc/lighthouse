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
from typing import cast

from ulid import ULID

from glimmer.common.aio.types import AsyncFunction
from glimmer.common.events import Emitter
from glimmer.common.time_ext import time_ms


@dataclass(repr=False, slots=True)
class Tracker:
    """A simple tracker for (long running) operations.

    NOTE: This is currently used exclusively by the RPC service to keep track of blocking RPC calls so that it can
    inform the client when it's busy.
    """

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

        self.on_started.fire(call)

        try:
            yield
        finally:
            call.finished_ms = time_ms()

            async with self._lock:
                self._pending.pop(call.ulid)
                self._completed.append(call)

            self.on_completed.fire(call)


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
