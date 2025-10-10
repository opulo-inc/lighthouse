# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from types import FunctionType
from typing import Final, cast, overload

from glimmer.common import marks

from .activity import IActivity

#
# Markers are used to keep track of activities and actions
#

activity_marker: Final[marks.MarkDecorator] = marks.create("framework.activity")
action_marker: Final[marks.MarkDecorator] = marks.create("framework.activity.action")


def marked_activities() -> Sequence[type[IActivity]]:
    return cast(Sequence[type[IActivity]], activity_marker.targets())


def marked_actions() -> Sequence[FunctionType]:
    return cast(Sequence[FunctionType], action_marker.targets())


#
# Specialized decorators for @activity and @action
#


@overload
def activity[T: type[IActivity]](__target: T, /) -> T: ...
@overload
def activity(__target: None = None, /, *, name: str | None = None) -> marks.BakedMarkDecorator: ...
def activity(__target: marks.Markable | None = None, /, **kwargs):
    """Decorator to set activity options, it's not required to use this decorator."""
    if __target is None:
        return activity_marker(**kwargs)
    return activity_marker(__target)


@overload
def action[T: FunctionType](__target: T, /) -> T: ...
@overload
def action(__target: None = None, /, *, allow_while_inactive: bool = False) -> marks.BakedMarkDecorator: ...
def action(__target: marks.Markable | None = None, /, **kwargs):
    """Decorator to mark methods as actions in an activity."""
    if __target is None:
        return action_marker(**kwargs)
    return action_marker(__target)
