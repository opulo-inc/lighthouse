# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import functools
import inspect
from collections.abc import Callable, Generator, Iterable, Mapping, Sequence
from dataclasses import InitVar, dataclass, field
from pathlib import PurePosixPath
from types import FunctionType, MethodType
from typing import Any, Final, Protocol, cast, overload

import pydantic

from glimmer.common import marks
from glimmer.common.change_notifier import IListenable
from glimmer.common.dataclasses_ext import DataclassInstance
from glimmer.common.string_case import to_snake_case


class ActivityKey(PurePosixPath):
    pass


type ActivityState = Mapping[str, Any] | DataclassInstance | pydantic.BaseModel
"""State of an activity, which can be a dictionary, a dataclass instance, or a Pydantic model- basically, anything that
can be (eventually) serialized to JSON via `state_converter`."""


class IActivity[T: ActivityState](IListenable, Protocol):
    @property
    def state(self) -> T: ...

    def on_start(self) -> None: ...
    def on_resume(self) -> None: ...
    def on_pause(self) -> None: ...
    def on_stop(self) -> None: ...


#
# Decorators for @activity and @action
#

_activity_marker: Final[marks.MarkDecorator] = marks.create("framework.activity")


@overload
def activity[T: type[IActivity]](__target: T, /) -> T: ...
@overload
def activity(__target: None = None, /, *, name: str | None = None) -> marks.BakedMarkDecorator: ...
def activity(__target: marks.Markable | None = None, /, **kwargs):
    """Decorator to set activity options, it's not required to use this decorator."""
    if __target is None:
        return _activity_marker(**kwargs)
    return _activity_marker(__target)


def marked_activities() -> Sequence[type[IActivity]]:
    return cast(Sequence[type[IActivity]], _activity_marker.targets())


_action_marker: Final[marks.MarkDecorator] = marks.create("framework.activity.action")


@overload
def action[T: FunctionType](__target: T, /) -> T: ...
@overload
def action(__target: None = None, /, *, allow_while_inactive: bool = False) -> marks.BakedMarkDecorator: ...
def action(__target: marks.Markable | None = None, /, **kwargs):
    """Decorator to mark methods as actions in an activity."""
    if __target is None:
        return _action_marker(**kwargs)
    return _action_marker(__target)


def marked_actions() -> Sequence[FunctionType]:
    return cast(Sequence[FunctionType], _action_marker.targets())


#
# Introspection
#


type ActivityFactory = Callable[[], IActivity]
type ActivityClass = type[IActivity]
type ActivityClassOrFactory = ActivityFactory | ActivityClass
type ActivityClassOrInstance = ActivityClass | IActivity


@dataclass(kw_only=True, slots=True, frozen=True)
class ActivityDefinition:
    activity: type[IActivity]
    name: str
    actions: ActionDefinitionMap

    @classmethod
    def create(cls, activity: ActivityClassOrInstance) -> ActivityDefinition:
        if not isinstance(activity, type):
            activity = activity.__class__
        return cls._create(activity)

    @classmethod
    @functools.cache
    def _create(cls, activity: ActivityClass) -> ActivityDefinition:
        mark = _activity_marker.get(activity)
        kwargs = dict(name=default_name(activity)) | dict(mark.kwargs if mark else {})

        action_members = (
            member
            for _, member in inspect.getmembers(
                activity,
                lambda f: inspect.isfunction(f) and _action_marker.has(f),
            )
        )

        actions_map = ActionDefinitionMap(
            actions=(
                ActionDefinition.create(
                    function=member,
                )
                for member in action_members
            )
        )

        return cls(
            activity=activity,
            name=kwargs["name"],
            actions=actions_map,
        )


type ActionKey = str | FunctionType | MethodType


@dataclass(kw_only=True, slots=True, frozen=True)
class ActionDefinitionMap:
    actions: InitVar[Iterable[ActionDefinition]]

    # NOTE: This is space-inefficient, but there aren't that many actions on each activity and there aren't that many
    # activities, so it's a small cost for O(1) lookups.
    _actions_by_method_name: dict[str, ActionDefinition] = field(init=False, repr=False)
    _actions_by_action_name: dict[str, ActionDefinition] = field(init=False, repr=False)

    def __post_init__(self, actions: Iterable[ActionDefinition]):
        actions = list(actions)
        object.__setattr__(self, "_actions_by_method_name", {action.method_name: action for action in actions})
        object.__setattr__(self, "_actions_by_action_name", {action.action_name: action for action in actions})

    def by_action_name(self, name: str) -> ActionDefinition:
        return self._actions_by_action_name[name]

    def by_method_name(self, name: str) -> ActionDefinition:
        return self._actions_by_method_name[name]

    def keys(self) -> Generator[str]:
        yield from self._actions_by_action_name.keys()

    def items(self) -> Generator[tuple[str, ActionDefinition]]:
        yield from self._actions_by_action_name.items()

    def __getitem__(self, key: ActionKey) -> ActionDefinition:
        if not isinstance(key, str):
            return self.by_method_name(key.__name__)
        return self.by_action_name(key)

    def __len__(self) -> int:
        return len(self._actions_by_action_name)

    __iter__ = keys


@dataclass(kw_only=True, slots=True, frozen=True)
class ActionDefinition:
    function: FunctionType
    action_name: str
    allow_while_inactive: bool

    @property
    def method_name(self) -> str:
        return self.function.__name__

    @classmethod
    def create(cls, function: FunctionType | MethodType) -> ActionDefinition:
        if isinstance(function, MethodType):
            function = function.__func__

        mark = _action_marker.get(function)
        kwargs: dict[str, Any] = dict(allow_while_inactive=False) | dict(**mark.kwargs if mark else {})

        method_name = function.__name__
        action_name = kwargs.pop("name", method_name)

        return cls(function=function, action_name=action_name, **kwargs)

    def resolve(self, activity: IActivity) -> MethodType:
        """Returns the bound method on the given activity, ready to be invoked."""
        return getattr(activity, self.method_name)


#
# Helpers
#


def default_name(activity: ActivityClassOrInstance):
    if not isinstance(activity, type):
        activity = activity.__class__

    classname = activity.__name__

    name = to_snake_case(classname.replace("Activity", ""))

    if name:
        return name

    modulename = activity.__module__

    name = modulename.rsplit(".", 1)[-1]

    return name
