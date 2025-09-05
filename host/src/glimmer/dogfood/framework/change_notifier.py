# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Utility class for notifying listeners of changes.

This is largely based on Flutter's `ChangeNotifier` and is built on top of the `glimmer.common.events`, which does the
heavy lifting.

Refs:
- https://github.com/flutter/flutter/blob/main/packages/flutter/lib/src/foundation/change_notifier.dart
"""

# TODO: Move this into `glimmer.common` once we graduate from dogfood.

from __future__ import annotations

import functools
from collections.abc import Callable, Generator
from contextlib import AbstractContextManager, contextmanager, suppress
from dataclasses import dataclass, field
from typing import Any, Concatenate, Protocol, cast, overload, override, runtime_checkable

from glimmer.common import events, logging

type VoidCallback = Callable[[], Any]
type RemoveListener = events.RemoveListener


@runtime_checkable
class IListenable(Protocol):
    """Protocol for types that keep track of listeners."""

    @property
    def has_listeners(self) -> bool: ...
    def add_listener(self, callback: VoidCallback) -> RemoveListener: ...
    def remove_listener(self, callback: VoidCallback) -> None: ...
    def remove_listeners(self) -> None: ...


@runtime_checkable
class SupportsNotifyListeners(Protocol):
    def notify_listeners(self) -> None: ...


@dataclass
class ChangeNotifier(IListenable, SupportsNotifyListeners):
    """A type that can notify listeners of changes."""

    __emitter: events.Emitter = field(init=False, repr=False, compare=False, hash=False, default_factory=events.Emitter)
    __trace_notify: bool = field(init=False, repr=False, compare=False, hash=False, default=False)

    def __del__(self):
        with suppress(AttributeError):
            self.remove_listeners()

    @override
    def notify_listeners(self):
        # TODO: Gracefully handle nested notify_listener contexts for the same object.
        if self.__trace_notify:
            logging.trace(
                f"{object.__repr__(self)}.notify_listeners() invoked",
                prefix="change_notifier",
                show_lines=False,
                show_locals=False,
            )

        self.__emitter.fire()

    @property
    @override
    def has_listeners(self) -> bool:
        return self.__emitter.has_listeners

    @override
    def add_listener(self, callback: VoidCallback) -> RemoveListener:
        return self.__emitter.event(callback)

    @override
    def remove_listener(self, callback: VoidCallback) -> None:
        self.__emitter.remove_listener(callback)

    @override
    def remove_listeners(self) -> None:
        self.__emitter.clear()


def enable_notify_listeners_trace(target: ChangeNotifier):
    """Enable tracing of notify_listeners calls for debugging purposes."""
    setattr(target, "_ChangeNotifier__trace_notify", True)  # noqa: B010


@overload
def notify_listeners(host: SupportsNotifyListeners, /) -> AbstractContextManager[None, bool | None]:
    """When used as a context manager, calls `host.notify_listeners()` upon exit."""
    ...


@overload
def notify_listeners[S: SupportsNotifyListeners, **P, R](method: Method[S, P, R], /) -> Method[S, P, R]:
    """When used as a method decorator, calls `self.notify_listeners()` when the function exits"""
    ...


def notify_listeners(host_or_method, /):
    if isinstance(host_or_method, SupportsNotifyListeners):
        # cast required due to pyright not being able to figure out that _GeneratorContextManager is assignable to AbstractContextManager.
        return cast(AbstractContextManager[None, bool | None], _notify_listeners_context(host_or_method))

    return _notify_listeners_decorator(host_or_method)


@contextmanager
def _notify_listeners_context(obj: SupportsNotifyListeners) -> Generator[None]:
    try:
        yield
    finally:
        obj.notify_listeners()


type Method[S, **P, T] = Callable[Concatenate[S, P], T]


def _notify_listeners_decorator[S: SupportsNotifyListeners, **P, R](
    target: Method[S, P, R],
) -> Method[S, P, R]:
    @functools.wraps(target)
    def wrapper(self: S, *args: P.args, **kwargs: P.kwargs) -> R:
        with _notify_listeners_context(self):
            return target(self, *args, **kwargs)

    return wrapper
