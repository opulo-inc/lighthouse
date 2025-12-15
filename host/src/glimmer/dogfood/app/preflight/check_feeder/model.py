# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.geometry import Vec3
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.job import Feeder
from glimmer.dogfood.app.preflight.common.step_observer import IStepObserver


class State(StateEnum):
    INITIAL = enum.auto()
    """Initial state, not started, so presence not yet checked"""

    CHECKING_PRESENCE = enum.auto()
    """Checking that the feeder is present"""

    NOT_PRESENT = enum.auto()
    """Checked presence but not present"""

    PRESENT = enum.auto()
    """Present but not yet starting moving to pick position"""

    MOVING_TO_PICK_POSITION = enum.auto()
    """Moving to the pick location"""

    CHECKING_PICK_POSITION = enum.auto()
    """Waiting for the operator to confirm pick position"""

    READY = enum.auto()
    """Ready - typically set when the feeder has already been checked in a previous preflight run"""

    DONE = enum.auto()
    """Confirmed or skipped, if optional"""


@dataclass(kw_only=True, slots=True)
class CheckFeeder:
    feeder: Final[Feeder]

    step_observer: IStepObserver | None = None

    state: State = field(init=False, default=State.INITIAL)
    was_skipped: bool = field(init=False, default=False)

    def __post_init__(self):
        if self.is_optional:
            self.state = State.READY
        elif self.feeder.is_initialized:
            self.finish_checking_presence(is_present=True)

    @property
    def name(self) -> str:
        return self.feeder.name

    @property
    def is_optional(self) -> bool:
        return self.is_ready_for_flight

    @property
    def is_ready_for_flight(self) -> bool:
        return self.feeder.is_ready_for_flight

    @property
    def is_present(self) -> bool:
        return self.feeder.is_initialized

    @property
    def is_confirmed(self) -> bool:
        return self.feeder.is_confirmed

    @property
    def is_done(self) -> bool:
        return self.state == State.DONE

    def start_checking_presence(self):
        self.feeder.is_initialized = False
        self.feeder.is_confirmed = False
        self.state = State.CHECKING_PRESENCE

    def finish_checking_presence(self, *, is_present: bool):
        if is_present:
            self.feeder.is_initialized = True
            self.state = State.PRESENT
        else:
            self.feeder.is_initialized = False
            self.feeder.is_confirmed = False
            self.state = State.NOT_PRESENT

    def start_moving_to_pick_position(self) -> tuple[str, Vec3]:
        assert self.feeder.pick_position is not None
        self.state = State.MOVING_TO_PICK_POSITION
        self.feeder.is_confirmed = False
        return self.feeder.nozzle, self.feeder.pick_position

    def finish_moving_to_pick_position(self):
        self.state = State.CHECKING_PICK_POSITION
        self.feeder.is_confirmed = False

    def set_default_pick_position(self, position: Vec3) -> Vec3:
        if self.feeder.pick_position is None:
            self.feeder.pick_position = position
            self.feeder.is_confirmed = False
        return self.feeder.pick_position

    def adjust_pick_position(self, position: Vec3) -> tuple[str, Vec3]:
        self.state.assert_in(State.CHECKING_PICK_POSITION)
        self.feeder.pick_position = position
        return self.feeder.nozzle, self.feeder.pick_position

    def confirm(self):
        self.state = self.state.transition(
            ...,
            State.DONE,
            (
                self.feeder.is_confirmable,
                "feeder must be confirmable",
            ),
        )
        self.feeder.is_confirmed = True

        if self.step_observer:
            self.step_observer.on_complete()

    def skip(self):
        self.state = self.state.transition(
            ...,
            State.DONE,
            (
                (
                    self.is_optional,
                    "must be optional",
                ),
                (
                    self.feeder.is_confirmable,
                    "feeder must be confirmable",
                ),
            ),
        )
        self.feeder.is_confirmed = True

        if self.step_observer:
            self.step_observer.on_skip()
