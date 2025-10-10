# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import functools
import inspect
from collections.abc import Generator, Iterable
from dataclasses import dataclass, field
from types import FunctionType, MethodType
from typing import Any

from glimmer.common.string_case import to_snake_case

from .activity import IActivity
from .markers import action_marker, activity_marker

type ActivityClass = type[IActivity]
type ActivityClassOrInstance = ActivityClass | IActivity
type ActionKey = str
type ActionFunctionOrKey = ActionKey | FunctionType | MethodType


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


@dataclass(kw_only=True, slots=True, frozen=True)
class ActivityDefinition:
    name: str
    activity: type[IActivity]
    actions: ActionDefinitions

    @classmethod
    def create(cls, activity: ActivityClassOrInstance) -> ActivityDefinition:
        if not isinstance(activity, type):
            activity = activity.__class__
        return cls._create(activity)

    @classmethod
    @functools.cache
    def _create(cls, activity: ActivityClass) -> ActivityDefinition:
        mark = activity_marker.get(activity)
        kwargs = dict(name=default_name(activity)) | dict(mark.kwargs if mark else {})

        action_members = (
            member
            for _, member in inspect.getmembers(
                activity,
                lambda f: inspect.isfunction(f) and action_marker.has(f),
            )
        )

        actions_map = ActionDefinitions.create(
            ActionDefinition.create(
                function=member,
            )
            for member in action_members
        )

        return cls(
            activity=activity,
            name=kwargs["name"],
            actions=actions_map,
        )


@dataclass(kw_only=True, slots=True, frozen=True)
class ActionDefinitions:
    # NOTE: This is space-inefficient, but there aren't that many actions on each activity and there aren't that many
    # activities, so it's a small cost for O(1) lookups.
    _actions_by_method_name: dict[str, ActionDefinition] = field(repr=False)
    _actions_by_action_name: dict[str, ActionDefinition] = field(repr=False)

    @classmethod
    def create(cls, actions: Iterable[ActionDefinition]):
        actions = list(actions)
        actions_by_method_name = {action.method_name: action for action in actions}
        actions_by_action_name = {action.name: action for action in actions}
        return cls(
            _actions_by_method_name=actions_by_method_name,
            _actions_by_action_name=actions_by_action_name,
        )

    def by_action_name(self, name: str) -> ActionDefinition:
        return self._actions_by_action_name[name]

    def by_method_name(self, name: str) -> ActionDefinition:
        return self._actions_by_method_name[name]

    def keys(self) -> Generator[str]:
        yield from self._actions_by_action_name.keys()

    def items(self) -> Generator[tuple[str, ActionDefinition]]:
        yield from self._actions_by_action_name.items()

    def __getitem__(self, key: ActionFunctionOrKey) -> ActionDefinition:
        if not isinstance(key, str):
            return self.by_method_name(key.__name__)
        return self.by_action_name(key)

    def __len__(self) -> int:
        return len(self._actions_by_action_name)

    __iter__ = keys


@dataclass(kw_only=True, slots=True, frozen=True)
class ActionDefinition:
    name: str
    method_name: str
    function: FunctionType
    allow_while_inactive: bool

    @classmethod
    def create(cls, function: FunctionType | MethodType) -> ActionDefinition:
        if isinstance(function, MethodType):
            function = function.__func__

        mark = action_marker.get(function)
        kwargs: dict[str, Any] = dict(allow_while_inactive=False) | dict(**mark.kwargs if mark else {})

        method_name = function.__name__
        action_name = kwargs.pop("name", method_name)

        return cls(function=function, method_name=method_name, name=action_name, **kwargs)

    def bind(self, activity: IActivity) -> MethodType:
        """Returns the bound method on the given activity, ready to be invoked."""
        return getattr(activity, self.method_name)
