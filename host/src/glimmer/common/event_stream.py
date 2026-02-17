# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

import asyncio
import contextlib
from collections.abc import AsyncIterator, Callable, Generator
from dataclasses import dataclass, field
from typing import Any, Final, override

from . import logging
from .events import IListenable

_LOG = logging.bind(prefix="event_stream")


@contextlib.contextmanager
def stream[V](event: IListenable[V]) -> Generator[AsyncEventStream[V]]:
    s = AsyncEventStream()

    with event.add_listener(s.handle_event) as remove_listener:
        s.remove_listener = remove_listener

        with contextlib.closing(s) as s:
            yield s


@contextlib.contextmanager
def stream_many(*events: IListenable[Any]) -> Generator[AsyncEventStream[Any]]:
    """Create a stream from multiple events, merging their outputs into a single stream.

    More efficient than creating multiple streams and using `amerge`, since it only requires a single queue and task
    instead of one per event.

    NOTE: Unfortunately Python's typing doesn't allow us to preserve the types of individual events here, so the
          resulting stream is always `AsyncEventStream[Any]`.
    """
    s = AsyncEventStream()

    with contextlib.ExitStack() as stack:
        for event in events:
            stack.enter_context(event.add_listener(s.handle_event))

        s.remove_listener = stack.close

        with contextlib.closing(s) as s:
            yield s


@dataclass(repr=False, slots=True)
class AsyncEventStream[V](AsyncIterator[V]):
    """An async iterator that yields values emitted by one or more events.

    This is a **threadsafe** way to consume events in an async context. It's needed because `Event.emit()` can be
    called from any thread and will invoke listeners immediately, so it's unsafe to interact with an event loop on
    a different thread.

    This should be created from `stream` or `stream_many`, and will automatically subscribe to the event on entry and
    unsubscribe on exit. It can also be manually closed by calling `close()`. Events emitted after `close()` will be
    dropped.
    """

    loop: Final[asyncio.AbstractEventLoop] = field(default_factory=asyncio.get_running_loop)
    remove_listener: Callable[[], None] | None = field(default=None)
    is_closed: bool = field(init=False, default=False)

    _q: Final[asyncio.Queue[V]] = field(default_factory=asyncio.Queue, init=False)

    def handle_event(self, value: V):
        if self.is_closed:
            return

        try:
            self.loop.call_soon_threadsafe(self._try_put, value)
        except asyncio.InvalidStateError:
            self.is_closed = True
            _LOG.warning("event dropped, loop is closed", event_data=value)

    def _try_put(self, item: V):
        if self.is_closed:
            return

        with contextlib.suppress(asyncio.QueueShutDown):
            self._q.put_nowait(item)

    def close(self):
        self.is_closed = True
        self._q.shutdown()

        if self.remove_listener is not None:
            self.remove_listener()
            self.remove_listener = None

    @override
    def __aiter__(self) -> AsyncEventStream[V]:
        return self

    @override
    async def __anext__(self) -> V:
        if self.is_closed:
            raise StopAsyncIteration
        try:
            return await self._q.get()
        except asyncio.QueueShutDown:
            raise StopAsyncIteration from None
