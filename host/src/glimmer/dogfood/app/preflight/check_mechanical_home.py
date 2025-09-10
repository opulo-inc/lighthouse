# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Protocol

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.dogfood.framework import Err, Ok, Result, StateEnum


class IProvider(Protocol):
    def must_mechanical_home(self) -> bool: ...
    def prepare_for_mechanical_home(self) -> None: ...
    def mechanical_home(self) -> Result[None]: ...


class State(StateEnum):
    INITIAL = enum.auto()
    PREPARED = enum.auto()
    HOMING = enum.auto()
    HOMED = enum.auto()
    ERRORED = enum.auto()
    CONFIRMED = enum.auto()
    SKIPPED = enum.auto()


@dataclass(slots=True, kw_only=True)
class CheckMechanicalHome(ChangeNotifier):
    State = State
    provider: IProvider

    result: Result[None] | None = field(default=None, init=False)
    state: State = field(init=False, default=State.INITIAL)

    @property
    def required(self) -> bool:
        return self.provider.must_mechanical_home()

    @property
    def completed(self) -> bool:
        return self.state in (State.CONFIRMED, State.SKIPPED)

    @property
    def confirmed(self) -> bool:
        return self.state == State.CONFIRMED

    @property
    def skipped(self) -> bool:
        return self.state == State.SKIPPED

    @notify_listeners
    def skip(self):
        self.state = self.state.transition(
            State.INITIAL,
            State.SKIPPED,
            (self.required is False, "required"),
        )

    @notify_listeners
    def prepare(self):
        self.state = self.state.transition((State.INITIAL, State.ERRORED, State.HOMED), State.PREPARED)

        # TODO: It's possible for this to fail as well, since it sends GCode.
        self.provider.prepare_for_mechanical_home()

    @notify_listeners
    def home(self) -> Result[None]:
        self.state = self.state.transition((State.PREPARED, State.ERRORED, State.HOMED), State.HOMING)

        self.result = None

        self.notify_listeners()

        self.result = self.provider.mechanical_home()

        match self.result:
            case Ok():
                self.state = State.HOMED
            case Err():
                self.state = State.ERRORED

        return self.result

    @notify_listeners
    def confirm(self):
        self.state = self.state.transition(State.HOMED, State.CONFIRMED)
