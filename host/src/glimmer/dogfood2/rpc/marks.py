# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from types import FunctionType
from typing import Final, overload

from glimmer.common import marks

controller_marker: Final[marks.MarkDecorator] = marks.create("rpc.controller")
method_marker: Final[marks.MarkDecorator] = marks.create("rpc.method")


@overload
def controller[T: type](__target: T, /) -> T: ...
@overload
def controller(__target: None = None, /, *, prefix: str | None = None) -> marks.BakedMarkDecorator: ...
def controller(__target: marks.Markable | None = None, /, **kwargs):
    if __target is None:
        return controller_marker(**kwargs)
    return controller_marker(__target)


@overload
def method[T: FunctionType](__target: T, /) -> T: ...
@overload
def method(__target: None = None, /, *, name: str) -> marks.BakedMarkDecorator: ...
def method(__target: marks.Markable | None = None, /, **kwargs):
    """Decorator to mark methods as actions in an activity."""
    if __target is None:
        return method_marker(**kwargs)
    return method_marker(__target)
