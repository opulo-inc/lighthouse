# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import contextlib
import queue
from collections.abc import AsyncGenerator, Callable, Generator, Iterable
from dataclasses import dataclass, field
from functools import partial
from typing import Any, Final

import pydantic

from glimmer.common import jsonrpc, logging
from glimmer.common.aio.scoped_executor import scoped_executor, to_thread

from .types import NotifierFunction


@dataclass(kw_only=True, slots=True)
class Notifiers:
    _notifiers: dict[str, NotifierFunction] = field(default_factory=dict)

    log: Final[logging.Logger] = field(init=False, default_factory=lambda: logging.named("rpc.notifiers"))

    def register(self, fn: NotifierFunction, name: str | None = None):
        name = name or fn.__name__
        self._notifiers[name] = fn

    @property
    def names(self) -> Iterable[str]:
        return self._notifiers.keys()

    async def subscribe(self) -> AsyncGenerator[jsonrpc.Notification]:
        """Subscribe to and stream `jsonrpc.Notification`s from all notifiers.

        Under the hood, this *synchronously* gathers all notifications emitted by notifiers into a thread-safe queue
        and then consumes that queue to yield them asynchronously. This allows notifiers to be implemented as
        synchronous functions that call `notify()` without needing to worry about async or threading at all, while
        still allowing async subscribers like websocket/SSE to consume notifications asynchronously.

        Note that it's important that the `notify` function provided to notifiers is thread-safe, since notifiers may
        listen to events from any thread and invoke `notify()` from there.
        """
        q = queue.Queue()

        def callback(notification: jsonrpc.Notification):
            with contextlib.suppress(queue.ShutDown):
                q.put_nowait(notification)

        with self.subscribe_with_callback(callback):
            async for notification in _stream_queue(q):
                yield notification

    @contextlib.contextmanager
    def subscribe_with_callback(self, callback: Callable[[jsonrpc.Notification], None]) -> Generator[None]:
        """Lower-level context manager that starts all notifiers and wires them up to `callback`, which is invoked
        each time the notifier calls `notify()`. The callback is given the fully realized `jsonrpc.Notification`.

        Once the context manager exits, all notifiers are also exited, so no further notifications will be sent to
        the callback after that point.
        """

        def notify(name: str, value: Any):
            if (notification := self._to_notification(name, value)) is not None:
                callback(notification)

        with self._notifiers_context(notify):
            yield

    @contextlib.contextmanager
    def _notifiers_context(self, callback: Callable[[str, Any], None]):
        """A context manager that enters all registered notifiers, wiring them up to `callback`, and subsequently exits
        them when the context is exited.

        `callback` is invoked with the registered name and the value passed to `notify()`.
        """
        with contextlib.ExitStack() as stack:
            for name, method in self._notifiers.items():
                stack.enter_context(method(partial(callback, name)))

            yield

    def _to_notification(self, name: str, value: Any) -> jsonrpc.Notification | None:
        """Converts the given name and value to a `jsonrpc.Notification`, if possible. If the value fails validation,
        logs an error and returns None."""
        try:
            return jsonrpc.Notification(name=name, value=value)
        except pydantic.ValidationError as err:
            self.log.error(f"Failed to serialize notification {name}: {err}")
            return None


async def _stream_queue[T](q: queue.Queue[T]) -> AsyncGenerator[T]:
    async with scoped_executor() as executor:
        try:
            while True:
                try:
                    value = await to_thread(executor, q.get)
                    yield value

                except queue.Empty:
                    continue

                except queue.ShutDown:
                    break
        finally:
            # This is important, as it ensures that the `to_thread(..., q.get)` call will unblock before the
            # executor is shut down.
            q.shutdown(immediate=True)
