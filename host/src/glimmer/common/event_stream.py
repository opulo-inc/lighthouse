# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

import asyncio
import contextlib
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Final, override

from . import logging
from .events import IListenable, RemoveListener

_LOG = logging.bind(prefix="event_stream")


@dataclass(repr=False, slots=True)
class AsyncEventStream[V](AsyncIterator[V]):
    """An async iterator that listens to an event and yields values emitted by that event.

    This is a **threadsafe** way to consume events in an async context. It's needed because `Event.emit()` can be
    called from any thread and will invoke listeners immediately, so it's unsafe to interact with an event loop on
    a different thread.

    This should be used as a context manager, and will automatically subscribe to the event on entry and unsubscribe on
    exit. It can also be manually closed by calling `close()`. Events emitted after `close()` will be dropped.
    """

    event: IListenable[V] = field(repr=False)

    loop: Final[asyncio.AbstractEventLoop] = field(default_factory=asyncio.get_running_loop)
    is_closed: bool = field(init=False, default=False)

    _q: Final[asyncio.Queue[V]] = field(default_factory=asyncio.Queue, init=False)
    _remove_listener: RemoveListener | None = field(init=False, default=None, repr=False)

    def _handle_event(self, value: V):
        if self.is_closed:
            return

        try:
            self.loop.call_soon_threadsafe(self._try_put, value)
        except asyncio.InvalidStateError:
            self.is_closed = True
            _LOG.warning("event dropped, loop is closed", event_data=value)

        _LOG.info("try_put queued", event_data=value)

    def _try_put(self, item: V):
        if self.is_closed:
            return

        with contextlib.suppress(asyncio.QueueShutDown):
            self._q.put_nowait(item)

    def close(self):
        self.is_closed = True
        self._q.shutdown()
        if self._remove_listener is not None:
            self._remove_listener()
            self._remove_listener = None

    def __enter__(self):
        self._remove_listener = self.event.add_listener(self._handle_event)
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

    @override
    def __aiter__(self) -> AsyncEventStream[V]:
        if not self._remove_listener:
            msg = "AsyncEventStream must be used as a context manager"
            raise RuntimeError(msg)
        return self

    @override
    async def __anext__(self) -> V:
        if self.is_closed:
            raise StopAsyncIteration
        try:
            return await self._q.get()
        except asyncio.QueueShutDown:
            raise StopAsyncIteration from None
