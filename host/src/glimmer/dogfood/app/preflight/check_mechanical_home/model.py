# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field

from glimmer.common.result import Err, Ok, Result
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.preflight.common.step_observer import IStepObserver


class State(StateEnum):
    INITIAL = enum.auto()
    """Step not started"""

    PREPARING = enum.auto()
    """Disabling stepper motors and preparing to home"""

    PREPARED = enum.auto()
    """Stepper motors off, ready for operator to start homing"""

    HOMING = enum.auto()
    """Homing in progress"""

    ERRORED = enum.auto()
    """An error occurred while homing"""

    HOMED = enum.auto()
    """Homing complete (or previously done), pending operator confirmation"""

    DONE = enum.auto()
    """Confirmed or skipped, if optional"""


type MechanicalHomeResult = Result[None]


@dataclass(kw_only=True, slots=True)
class CheckMechanicalHome:
    step_observer: IStepObserver | None = None

    is_optional: bool = field(default=False, init=False)
    was_skipped: bool = field(default=False, init=False)
    state: State = field(init=False, default=State.INITIAL)
    result: MechanicalHomeResult | None = field(default=None, init=False, repr=False)

    @property
    def is_done(self):
        return self.state == State.DONE

    def start(self, *, was_previously_homed: bool = False):
        self.is_optional = was_previously_homed

        if was_previously_homed:
            self.state = State.HOMED
            self.result = Ok(None)
        else:
            self.start_preparing()

    def start_preparing(self):
        self.state = State.PREPARING
        # Once we start messing with the motors, the step must be completed
        self.is_optional = False

    def finish_preparing(self):
        self.state = self.state.transition(
            State.PREPARING,
            State.PREPARED,
        )

    def start_homing(self):
        self.state = self.state.transition(State.PREPARED, State.HOMING)
        self.result = None

    def finish_homing(self, *, result: MechanicalHomeResult):
        self.state.assert_in(State.HOMING)

        self.result = result
        match result:
            case Ok():
                self.state = State.HOMED
            case Err():
                self.state = State.ERRORED

    def confirm(self):
        self.state = self.state.transition(
            State.HOMED,
            State.DONE,
        )
        if self.step_observer:
            self.step_observer.on_complete()

    def skip(self):
        self.state = self.state.transition(
            State.HOMED,
            State.DONE,
            (self.is_optional, "must be optional"),
        )
        self.was_skipped = True
        if self.step_observer:
            self.step_observer.on_skip()
