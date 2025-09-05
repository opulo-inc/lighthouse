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

from .statemachine import InvalidStateError, StateEnum


class State(StateEnum):
    CREATED = enum.auto()
    STARTED = enum.auto()
    RUNNING = enum.auto()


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
        return self._state in (State.STARTED, State.RUNNING)

    def start(self) -> Generator[Action]:
        match self._state:
            case State.CREATED:
                yield from self._start()
                yield from self._resume()

            case State.STARTED:
                yield from self._resume()

            case _:
                msg = f"can not start or resume {self!r} from {self._state} state"
                raise InvalidStateError(msg)

    def pause(self) -> Generator[Action]:
        match self._state:
            case State.RUNNING:
                yield from self._pause()

            case _:
                msg = f"can not pause {self!r} from {self._state} state"
                raise InvalidStateError(msg)

    def stop(self) -> Generator[Action]:
        match self._state:
            case State.RUNNING:
                yield from self._pause()
                yield from self._stop()

            case State.STARTED:
                yield from self._stop()

            case _:
                msg = f"can not stop {self!r} from {self._state} state"
                raise InvalidStateError(msg)

    def _start(self):
        self._log.info("starting...")
        yield Action.ON_START
        self._state = State.STARTED
        self._log.success("started")

    def _resume(self):
        self._log.info("resuming...")
        yield Action.ON_RESUME
        self._state = State.RUNNING
        self._log.success("resumed")

    def _pause(self):
        self._log.info("pausing...")
        yield Action.ON_PAUSE
        self._state = State.STARTED
        self._log.success("paused")

    def _stop(self):
        self._log.info("stopping...")
        yield Action.ON_STOP
        self._state = State.CREATED
        self._log.success("stopped")

    @override
    def __repr__(self) -> str:
        return f"Lifecycle(name={self.name}, state={self.state})"
