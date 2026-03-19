# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Iterable
from contextlib import AbstractContextManager
from types import FunctionType, MethodType
from typing import Any, Final, overload

from glimmer.common import marks

controller_marker: Final[marks.MarkDecorator] = marks.create("rpc.controller")
method_marker: Final[marks.MarkDecorator] = marks.create("rpc.method")
notifier_marker: Final[marks.MarkDecorator] = marks.create("rpc.notifier")


@overload
def controller[T: type](__target: T, /) -> T: ...
@overload
def controller(__target: None = None, /, *, prefix: str | None = None) -> marks.BakedMarkDecorator: ...
def controller(__target: marks.Markable | None = None, /, **kwargs):
    """Decorator to mark a class as an RPC controller, which can contain methods marked with `@method`."""
    if __target is None:
        return controller_marker(**kwargs)
    return controller_marker(__target)


@overload
def method[T: FunctionType](__target: T, /) -> T: ...
@overload
def method(__target: None = None, /, *, name: str) -> marks.BakedMarkDecorator: ...
def method(__target: marks.Markable | None = None, /, **kwargs):
    """Decorator to mark RPC methods in a controller."""
    if __target is None:
        return method_marker(**kwargs)
    return method_marker(__target)


type Notify = Callable[[Any], None]
type NotifierFunction = Callable[[Notify], AbstractContextManager[None]]
type NotifierMethod = Callable[[Any, Notify], AbstractContextManager[None]]


@overload
def notifier[T: NotifierFunction | NotifierMethod](__target: T, /) -> T: ...
@overload
def notifier(__target: None = None, /, *, name: str) -> marks.BakedMarkDecorator: ...
def notifier(__target: marks.Markable | None = None, /, **kwargs):
    """Decorator to mark methods as an notification stream in a controller."""
    if __target is None:
        return notifier_marker(**kwargs)
    return notifier_marker(__target)


def methods(controller: object) -> Iterable[tuple[str, MethodType]]:
    marker: marks.Mark | None = controller_marker.get(controller.__class__)
    if marker:
        prefix = marker.kwargs.get("prefix")
    else:
        prefix = None

    for name, fn, mark in method_marker.methods(type(controller)):
        method = MethodType(fn, controller)

        name_ = mark.kwargs.get("name", name)
        prefixed_name = ".".join(filter(None, (prefix, name_)))

        yield prefixed_name, method


def notifiers(controller: object) -> Iterable[tuple[str, NotifierFunction]]:
    marker = controller_marker.get(controller.__class__)
    if marker:
        prefix = marker.kwargs.get("prefix")
    else:
        prefix = None

    for name, fn, mark in notifier_marker.methods(type(controller)):
        method = MethodType(fn, controller)

        name_ = mark.kwargs.get("name", name)
        prefixed_name = ".".join(filter(None, (prefix, name_)))

        yield prefixed_name, method
