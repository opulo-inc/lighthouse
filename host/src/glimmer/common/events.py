# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

import functools
from collections.abc import Callable
from typing import Any, Protocol

type EventCallback[**T] = Callable[T, Any]
type RemoveListener = Callable[..., None]


class Event[**T](Protocol):
    def __call__(self, listener: EventCallback[T]) -> RemoveListener: ...


class FireEvent[**T](Protocol):
    def __call__(self, *args: T.args, **kwargs: T.kwargs) -> None: ...


class Emitter[**T]:
    _listeners: set[EventCallback]

    def __init__(self):
        super().__init__()
        self._listeners = set()

    @classmethod
    def pair(cls) -> tuple[Event[T], FireEvent[T]]:
        """Convenience constructor that returns a Event and a function to fire the event."""
        emitter = cls()
        return emitter.event, emitter.fire

    @property
    def event(self) -> Event[T]:
        return self.add_listener

    @property
    def has_listeners(self) -> bool:
        return bool(self._listeners)

    def clear(self):
        self._listeners.clear()

    def fire(self, *args: T.args, **kwargs: T.kwargs):
        if not self._listeners:
            return

        errs = []

        for listener in self._listeners:
            try:
                listener(*args, **kwargs)
            except Exception as err:  # noqa: BLE001
                errs.append(err)

        if errs:
            msg = "error while executing event listeners"
            raise ExceptionGroup(msg, errs)

    def add_listener(self, listener: EventCallback[T]) -> RemoveListener:
        self._listeners.add(listener)
        return functools.partial(self.remove_listener, listener)

    def remove_listener(self, listener):
        self._listeners.discard(listener)
