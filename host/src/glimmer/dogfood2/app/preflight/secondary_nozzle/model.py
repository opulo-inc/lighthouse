# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import ClassVar, Final

from glimmer.common.geometry import Vec3
from glimmer.common.geometry.vec2 import Vec2
from glimmer.common.result import Err, Ok, is_ok
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood2.app.preflight import check, measurement
from glimmer.vision.timeline import ImageOrSupportsToImage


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

    MOVED_TO_REFERENCE = enum.auto()
    """Finished moving to reference position, ready to measure"""

    MEASURING = enum.auto()
    """Performing a vision-assisted measurement"""

    MEASURED = enum.auto()
    """Measured and pending operator confirmation"""

    FAILED = enum.auto()
    """Measurement failed, pending operator action."""

    MODIFIED = enum.auto()
    """Measurement failed, operator has changed the options, or jogged, awaiting operator action"""

    DONE = enum.auto()
    """Confirmed or skipped, if optional"""


_ADJUSTABLE_STATES: Final = (State.MEASURED, State.MODIFIED, State.FAILED)


@dataclass(kw_only=True, slots=True)
class Check(check.Check):
    NAME: ClassVar[str] = "secondary_nozzle"

    name: str = "secondary"
    options: measurement.NozzleOptions = field(default_factory=measurement.NozzleOptions)

    reference_position: Vec3 = Vec3()
    """The position of the reference marker - typically, the bottom camera position at focal z"""

    initial_offset: Vec3 = Vec3()
    """The initial nozzle offset"""

    position: Vec3 = Vec3()
    """The current position of the head of the machine - not the nozzle"""

    state: State = field(init=False, default=State.INITIAL)
    was_manual: bool = field(init=False, default=False)
    result: measurement.XYResult | None = field(init=False, default=None)
    result_image_url: str | None = field(init=False, default=None)

    @property
    def offset(self) -> Vec3:
        return self.reference_position - self.position

    @property
    def initial_position(self) -> Vec3:
        return self.reference_position - self.initial_offset

    def start(self, *, name: str, reference_position: Vec3, initial_offset: Vec3):
        self.state = self.state.transition(State.INITIAL, State.STARTED)
        self.name = name
        self.initial_offset = initial_offset
        self.reference_position = reference_position
        self.position = reference_position - initial_offset

    def start_moving_to_reference(self) -> Vec3:
        self.state = State.MOVING_TO_REFERENCE
        return self.initial_position

    def finish_moving_to_reference(self):
        self.state = self.state.transition(State.MOVING_TO_REFERENCE, State.MOVED_TO_REFERENCE)
        self.position = self.initial_position

    def start_measuring(self) -> Vec3:
        self.state = self.state.transition(
            (
                State.MOVED_TO_REFERENCE,
                *_ADJUSTABLE_STATES,
            ),
            State.MEASURING,
        )
        self.result = None
        self.result_image_url = None
        return self.position

    def finish_measuring(self, result: measurement.XYResult) -> tuple[bool, Vec3, ImageOrSupportsToImage | None]:
        self.state.assert_in(State.MEASURING)
        self.result = result

        match result:
            case Ok(measurement):
                self.state = State.MEASURED
                self.position = Vec3(measurement.value, self.position.z)
                return True, self.position, measurement.image
            case Err(err):
                self.state = State.FAILED
                return False, self.position, err.image

    def adjust_position(self, position: Vec2 | Vec3) -> Vec3:
        self.state = self.state.transition(_ADJUSTABLE_STATES, State.MODIFIED)
        match position:
            case Vec2() as xy:
                self.position = Vec3(xy, self.position.z)
            case Vec3() as xyz:
                self.position = xyz
        return self.position

    def adjust_options(self, options: measurement.NozzleOptions):
        self.state = self.state.transition(_ADJUSTABLE_STATES, State.MODIFIED)
        self.options = options

    def confirm_measured(self) -> Vec3:
        self.state = self.state.transition(
            State.MEASURED,
            State.DONE,
            ((is_ok(self.result), "must have a valid measurement"),),
        )

        self.was_manual = False
        self.outcome = check.Outcome.COMPLETED

        return self.offset

    def confirm_manual(self) -> Vec3:
        self.state = self.state.transition(
            (State.MODIFIED, State.MEASURED),
            State.DONE,
        )

        self.was_manual = True
        self.outcome = check.Outcome.COMPLETED

        return self.offset

    def skip(self):
        self.state = self.state.transition(State.STARTED, State.DONE)
        self.outcome = check.Outcome.SKIPPED
