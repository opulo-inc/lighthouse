# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Generator
from dataclasses import dataclass, field
from typing import final, override

from loglady import Logger

from glimmer.common import logging
from glimmer.common.statemachine import InvalidStateError, StateEnum


class State(StateEnum):
    CREATED = enum.auto()
    STARTED = enum.auto()
    ACTIVE = enum.auto()


class Action(enum.StrEnum):
    ON_START = enum.auto()
    ON_RESUME = enum.auto()
    ON_PAUSE = enum.auto()
    ON_STOP = enum.auto()


@final
@dataclass(kw_only=True, slots=True)
class Lifecycle:
    """Activity lifecycle state machine.

    This is a *pure* state machine - it yields actions that need to be taken to put the target into a specific
    lifecycle state. It does not call methods itself. See `ActivityHandle` for how this is used.

    Refs:
    - https://developer.android.com/topic/libraries/architecture/lifecycle#lc
    - https://developer.android.com/reference/androidx/lifecycle/Lifecycle.State?hl=en
    """

    State = State
    Action = Action

    name: str = field(default="<unnamed>")
    _state: State = field(init=False, default=State.CREATED)
    _log: Logger = field(init=False)

    def __post_init__(self):
        self._log = logging.bind(prefix=f"framework.lifecycle {self.name}")

    @property
    def state(self) -> State:
        return self._state

    @property
    def is_active(self) -> bool:
        return self._state == State.ACTIVE

    @property
    def is_at_least_started(self) -> bool:
        return self._state in (State.STARTED, State.ACTIVE)

    def start(self) -> Generator[Action]:
        match self._state:
            case State.CREATED:
                yield Action.ON_START
                self._state = State.STARTED
                yield Action.ON_RESUME
                self._state = State.ACTIVE

            case State.STARTED:
                yield Action.ON_RESUME
                self._state = State.ACTIVE

            case _:
                msg = f"can not start or resume {self!r} from {self._state} state"
                raise InvalidStateError(msg)

        self._state = State.ACTIVE

    def pause(self) -> Generator[Action]:
        match self._state:
            case State.ACTIVE:
                yield Action.ON_PAUSE
                self._state = State.STARTED

            case _:
                msg = f"can not pause {self!r} from {self._state} state"
                raise InvalidStateError(msg)

        self._state = State.STARTED

    def stop(self) -> Generator[Action]:
        match self._state:
            case State.CREATED:
                return

            case State.ACTIVE:
                yield Action.ON_PAUSE
                self._state = State.STARTED
                yield Action.ON_STOP
                self._state = State.CREATED

            case State.STARTED:
                yield Action.ON_STOP
                self._state = State.CREATED

    @override
    def __repr__(self) -> str:
        return f"Lifecycle(name={self.name}, state={self.state})"
