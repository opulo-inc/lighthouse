# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Basic, synchronous event emitter and listener implementation."""

from __future__ import annotations

import functools
from collections.abc import Callable, Generator, Hashable, Iterable
from contextlib import AbstractContextManager
from dataclasses import dataclass, field
from typing import Any, Protocol, override, runtime_checkable

from . import logging

_LOG = logging.named("events")

type Callback[**T] = Callable[T, Any]


class Listen[**T](Protocol):
    """Protocol for the `add_listener()` and `IEvent.__call__()` functions.

    Useful for when you want to pass around just the ability to subscribe to an event, useful for
    narrowing interfaces for testing, and stubbing.
    """

    def __call__(self, callback: Callback[T]) -> RemoveListener: ...


@dataclass(slots=True, repr=False, frozen=True)
class RemoveListener(AbstractContextManager):
    """A callable that removes a listener when called, returned by `Listen` and `IListenable.add_listener()`.

    Presented as a small wrapper instead of a bare callable so that it can be used as a context manager to automatically
    remove the listener when the context exits.

    It is safe to invoke this multiple times, and from any thread, since the underlying listener will only be removed
    once.
    """

    _remove_callback: Callable[[], None]

    def __call__(self):
        self._remove_callback()

    @override
    def __enter__(self):  # pyright: ignore[reportMissingSuperCall]
        return self

    @override
    def __exit__(self, exc_type, exc_val, exc_tb):  # pyright: ignore[reportMissingSuperCall]
        self._remove_callback()


@runtime_checkable
class IListenable[**T](Protocol):
    """Protocol for types that keep track of listeners."""

    @property
    def has_listeners(self) -> bool: ...
    def add_listener(self, callback: Callback[T]) -> RemoveListener: ...
    def remove_listener(self, callback: Callback[T]) -> None: ...
    def remove_listeners(self) -> None: ...


class Emit[**T](Protocol):
    """Protocol for the `emit()` function.

    Useful for when you want to pass around just `emit()` without everything else, useful for
    narrowing interfaces for testing, and stubbing.
    """

    def __call__(self, *args: T.args, **kwargs: T.kwargs) -> None: ...


# TODO: Rename this to emitter
class IEvent[**T](Listen[T], IListenable[T], Protocol):
    def emit(self, *args: T.args, **kwargs: T.kwargs) -> None: ...


# TODO: Rename this to emitter
@dataclass(kw_only=True, slots=True, repr=False, frozen=True)
class Event[**T](IEvent[T]):
    _listeners: ListenerSet[Callback] = field(init=False, default_factory=lambda: ListenerSet())  # noqa: PLW0108 - lambda to avoid circular reference

    @override
    def emit(self, *args: T.args, **kwargs: T.kwargs):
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
            raise EmitErrors.flatten(self, errs)

    @property
    @override
    def has_listeners(self) -> bool:
        return bool(self._listeners)

    @override
    def remove_listeners(self):
        self._listeners.clear()

    @override
    def add_listener(self, callback):
        if callback == self.emit:
            msg = "cannot add the emitter as a listener to itself"
            raise ValueError(msg)

        self._listeners.add(callback)
        return RemoveListener(functools.partial(self.remove_listener, callback))

    __call__ = add_listener

    @override
    def remove_listener(self, callback):
        self._listeners.discard(callback)


@dataclass(kw_only=True, slots=True, repr=False, frozen=True)
class OneShotEmitter[**T](Event[T]):
    @override
    def emit(self, *args: T.args, **kwargs: T.kwargs):
        super().emit(*args, **kwargs)
        self.remove_listeners()


@dataclass(slots=True)
class ListenerSet[T: Hashable]:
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


class EmitErrors(ExceptionGroup):
    """An exception group that gathers exceptions raised by event listeners during an `emit()` call."""

    @classmethod
    def flatten(cls, emitter: Event, errs: Iterable[EmitErrors | Exception]) -> EmitErrors:
        collected = []

        for err in errs:
            match err:
                case EmitErrors():
                    collected.extend(err.exceptions)
                case _:
                    collected.append(err)

        err = EmitErrors("Unhandled exceptions in event listeners", collected)
        err.add_note(f"emitter={emitter!r}")

        return err
