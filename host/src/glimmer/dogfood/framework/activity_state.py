# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

import pydantic

from glimmer.common import time_ext
from glimmer.common.dataclasses_ext import DataclassInstance

from .activity_context import ActivityKey


@dataclass(slots=True, frozen=True, kw_only=True)
class ActivitySummary:
    """This is the client-visible description of an activity's state, including its explicit state (`ActivityState`)
    and metadata (`ActivityMeta`)."""

    state: ActivityState
    meta: ActivityMeta


type ActivityState = Mapping[str, Any] | DataclassInstance | pydantic.BaseModel | int | str | None
"""State of an activity as returned by `IActivity.state`. This can be a dictionary, a dataclass instance, or a Pydantic
model- basically, anything that can be (eventually) serialized to JSON via `unstructure_converter`/`pydantic`."""


@dataclass(slots=True, frozen=True, kw_only=True)
class ActivityMeta:
    """Metadata about a running activity - everything that isn't exposed by `ActivityState`. This is provided to the
    application via `ActivityHandle`."""

    id: int
    key: ActivityKey
    name: str
    is_current: bool
    running_action: RunningAction | None
    completed_action: CompletedAction | FailedAction | None
    failed_actions: dict[str, FailedAction]
    value: Any | None


@dataclass(kw_only=True, slots=True, frozen=True)
class RunningAction:
    id: int
    name: str
    started: int = field(default_factory=time_ext.time_ms)


@dataclass(kw_only=True, slots=True, frozen=True)
class CompletedAction:
    id: int
    name: str
    started: int
    finished: int = field(default_factory=time_ext.time_ms)

    @property
    def duration(self) -> float:
        return self.finished - self.started

    @classmethod
    def create(cls, pending: RunningAction):
        return cls(id=pending.id, name=pending.name, started=pending.started)


@dataclass(kw_only=True, slots=True, frozen=True)
class FailedAction:
    id: int
    name: str
    started: int
    finished: int = field(default_factory=time_ext.time_ms)
    error: BaseException

    @property
    def duration(self) -> float:
        return self.finished - self.started

    @classmethod
    def create(cls, pending: RunningAction, error: BaseException):
        return cls(id=pending.id, name=pending.name, started=pending.started, error=error)
