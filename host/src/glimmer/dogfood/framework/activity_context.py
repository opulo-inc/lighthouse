# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any, Final

from loglady import Logger

from . import lifecycle
from .activity import ActivityDefinition, ActivityKey
from .navigator import INavigator


@dataclass(kw_only=True, slots=True, frozen=True)
class ActivityContext:
    id: int
    key: ActivityKey
    definition: ActivityDefinition
    navigator: INavigator
    is_active: bool
    lifecycle: lifecycle.State = field(default_factory=lambda: lifecycle.State.CREATED)
    log: Logger
    run_action_next_: Callable[[Callable], None]

    @property
    def name(self) -> str:
        return self.definition.name

    def run_action_next[**P](self, action: Callable[P, Any], *args: P.args, **kwargs: P.kwargs) -> None:
        return self.run_action_next_(action, *args, **kwargs)


def activity_context() -> ActivityContext:
    """Gets the current activity context, raises LookupError if not set. Typically you'll use `BaseActivity.context` instead."""
    return current_activity_context.get()


current_activity_context: Final[ContextVar[ActivityContext]] = ContextVar("current_activity_context")
