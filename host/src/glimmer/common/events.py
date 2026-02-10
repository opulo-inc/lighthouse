# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

import functools
from collections.abc import Callable, Generator, Hashable, Iterable
from dataclasses import dataclass, field
from typing import Any, Protocol, override

type EventCallback[**T] = Callable[T, Any]
type RemoveListener = Callable[..., None]


class Event[**T](Protocol):
    def __call__(self, listener: EventCallback[T]) -> RemoveListener: ...


class FireEvent[**T](Protocol):
    def __call__(self, *args: T.args, **kwargs: T.kwargs) -> None: ...


@dataclass(kw_only=True, slots=True, repr=False)
class Emitter[**T]:
    _listeners: _ListenerSet[EventCallback] = field(init=False, default_factory=lambda: _ListenerSet())  # noqa: PLW0108 - lambda to avoid circular reference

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
                err.add_note(f"emitter={self!r}")
                err.add_note(f"listener={listener!r}")
                errs.append(err)

        if errs:
            raise EventListenerErrorGroup.flatten(self, errs)

    def add_listener(self, listener: EventCallback[T]) -> RemoveListener:
        self._listeners.add(listener)
        return functools.partial(self.remove_listener, listener)

    def remove_listener(self, listener):
        self._listeners.discard(listener)


@dataclass(kw_only=True, slots=True, repr=False)
class OneShotEmitter[**T](Emitter[T]):
    @override
    def fire(self, *args: T.args, **kwargs: T.kwargs):
        super().fire(*args, **kwargs)
        self.clear()


@dataclass(slots=True)
class _ListenerSet[T: Hashable]:
    # NOTE: This ensures that adding and removing listeners during callbacks operates without unexpected behavior, since
    # the set of listeners that the for loop sees is frozen. This implementation is based on the assumption that
    # modifications to the listener set are far rarer than iterations, so the cost of creating a new frozenset during
    # modifications doesn't cause a big impact.
    items: frozenset[T] = field(default_factory=frozenset)

    def add(self, item: T):
        self.items = self.items | {item}

    def discard(self, item: T):
        self.items = self.items - {item}

    def clear(self):
        self.items = frozenset()

    def __iter__(self) -> Generator[T]:
        yield from self.items

    def __bool__(self) -> bool:
        return bool(self.items)


class EventListenerErrorGroup(ExceptionGroup):
    @classmethod
    def flatten(cls, emitter: Emitter, errs: Iterable[EventListenerErrorGroup | Exception]) -> EventListenerErrorGroup:
        collected = []

        for err in errs:
            match err:
                case EventListenerErrorGroup():
                    collected.extend(err.exceptions)
                case _:
                    collected.append(err)

        err = EventListenerErrorGroup("Unhandled exceptions in event listeners", collected)
        err.add_note(f"emitter={emitter!r}")

        return err
