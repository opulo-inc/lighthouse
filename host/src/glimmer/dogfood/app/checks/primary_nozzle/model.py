# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import ClassVar

from glimmer.common.geometry import Vec3
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.checks import BaseCheck, StepOutcome


class State(StateEnum):
    INITIAL = enum.auto()
    """Not yet started"""

    STARTED = enum.auto()
    """Waiting on operator to either:
        - skip altogether, if optional
        - move to start location, if not
    """

    MOVING_TO_REFERENCE = enum.auto()
    """Moving the nozzle to the reference position"""

    PENDING = enum.auto()
    """Waiting for operator confirmation"""

    DONE = enum.auto()
    """Confirmed or skipped, if optional"""


@dataclass(kw_only=True, slots=True)
class Check(BaseCheck):
    NAME: ClassVar[str] = "primary_nozzle"

    name: str = "primary"

    reference_position: Vec3 = Vec3()
    """The position of the reference marker - typically, the homing fiducial"""

    initial_offset: Vec3 = Vec3()
    """The initial nozzle offset"""

    position: Vec3 = Vec3()
    """The current position of the head of the machine - not the nozzle"""

    state: State = field(init=False, default=State.INITIAL)

    @property
    def offset(self) -> Vec3:
        return self.reference_position - self.position

    @property
    def initial_position(self):
        return self.reference_position - self.initial_offset

    def start(self, *, name: str, reference_position: Vec3, initial_offset: Vec3):
        self.name = name
        self.reference_position = reference_position
        self.position = reference_position - initial_offset
        self.initial_offset = initial_offset
        self.state = State.STARTED

    def start_moving_to_reference(self) -> Vec3:
        self.state = State.MOVING_TO_REFERENCE
        return self.initial_position

    def finish_moving_to_reference(self):
        self.state = self.state.transition(State.MOVING_TO_REFERENCE, State.PENDING)
        self.position = self.initial_position

    def adjust_position(self, position: Vec3):
        self.state.assert_in(State.PENDING)
        self.position = position

    def confirm(self):
        self.state = self.state.transition(State.PENDING, State.DONE)
        self.outcome = StepOutcome.COMPLETED

    def skip(self):
        self.state = self.state.transition(State.STARTED, State.DONE)
        self.outcome = StepOutcome.SKIPPED
