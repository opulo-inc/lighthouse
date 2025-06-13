# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol, TypeGuard


class Workflow(Protocol):
    async def __call__(self) -> None: ...


class IAction(Protocol):
    name: str


class IContinuableAction(IAction):
    continue_event: IEvent


class IEvent(Protocol):
    name: str


@dataclass(frozen=True)
class Action(IAction):
    name: str


@dataclass(frozen=True)
class Event(IEvent):
    name: str


def iscontinuableaction(
    action: Any, *, name: str | None = None, event_type: type | None = None
) -> TypeGuard[IContinuableAction]:
    if name is not None and action.name != name:
        return False

    event = getattr(action, "continue_event", None)

    if not event:
        return False

    if event_type is not None and not isinstance(event, event_type):
        return False

    return event
