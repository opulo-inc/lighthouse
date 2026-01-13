# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import ClassVar

from glimmer.common.geometry import Vec2, Vec3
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

    MOVING_TO_INITIAL = enum.auto()
    """Moving the nozzle to the start position"""

    MOVED_TO_INITIAL = enum.auto()
    """Finished moving to the start position, ready to measure"""

    MEASURING_POSITION = enum.auto()
    """Performing a vision-assisted measurement of the camera's position"""

    POSITION_MEASURED = enum.auto()
    """Measured and pending operator confirmation"""

    POSITION_FAILED = enum.auto()
    """Measurement failed, awaiting operator action"""

    POSITION_MODIFIED = enum.auto()
    """Measurement failed, operator has changed the options, or jogged, awaiting operator action"""

    POSITION_CONFIRMED = enum.auto()
    """Operator has confirmed the position, ready to measure properties"""

    MEASURING_PIXELS_PER_MM = enum.auto()
    """Measuring pixels/mm"""

    PIXELS_PER_MM_MEASURED = enum.auto()
    """Measured pixels/mm and pending operator action"""

    PIXELS_PER_MM_FAILED = enum.auto()
    """pixels/mm could not be measured, pending operator action"""

    # TODO: Add additional steps to calibrate the workplane z / focal z difference.

    DONE = enum.auto()
    """Confirmed or skipped, if optional"""


_POSITION_ADJUSTABLE_STATES = (
    State.POSITION_MEASURED,
    State.POSITION_MODIFIED,
    State.POSITION_FAILED,
)


@dataclass(kw_only=True)
class Check(check.Check):
    NAME: ClassVar[str] = "bottom_camera"

    options: measurement.NozzleOptions = field(default_factory=measurement.NozzleOptions)

    initial_position: Vec3 = field(default_factory=Vec3)
    position: Vec3 = field(default_factory=Vec3)
    """Bottom position of the camera, Z is the focal Z"""

    initial_pixels_per_mm: float = field(default=1)
    pixels_per_mm: float = field(default=1)

    state: State = field(init=False, default=State.INITIAL)
    position_result: measurement.XYResult | None = field(init=False, default=None)
    position_result_image_url: str | None = field(init=False, default=None)
    pixels_per_mm_result: measurement.ScalarResult | None = field(init=False, default=None)
    pixels_per_mm_result_image_url: str | None = field(init=False, default=None)

    @property
    def measured_position(self) -> None | Vec3:
        if not is_ok(self.position_result):
            return None
        return Vec3(self.position_result.value.value, self.position.z)

    def start(self, *, position: Vec3, pixels_per_mm: float):
        self.state = self.state.transition(State.INITIAL, State.STARTED)
        self.initial_position = self.position = position
        self.initial_pixels_per_mm = self.pixels_per_mm = pixels_per_mm

    def start_moving_to_initial(self) -> Vec3:
        self.state = State.MOVING_TO_INITIAL
        return self.position

    def finish_moving_to_initial(self):
        self.state = self.state.transition(
            State.MOVING_TO_INITIAL,
            State.MOVED_TO_INITIAL,
        )
        self.position = self.position

    def start_measuring_position(self) -> Vec3:
        self.state = self.state.transition(
            (
                State.MOVED_TO_INITIAL,
                *_POSITION_ADJUSTABLE_STATES,
            ),
            State.MEASURING_POSITION,
        )
        self.position_result = None
        self.position_result_image_url = None
        return self.position

    def finish_measuring_position(
        self, result: measurement.XYResult
    ) -> tuple[bool, Vec3, ImageOrSupportsToImage | None]:
        self.state.assert_in(State.MEASURING_POSITION)
        self.position_result = result

        match result:
            case Ok(measurement):
                self.state = State.POSITION_MEASURED
                self.position = Vec3(measurement.value, self.position.z)
                return True, self.position, measurement.image
            case Err(err):
                self.state = State.POSITION_FAILED
                return False, self.position, err.image

    @property
    def can_adjust_position(self) -> bool:
        return self.state in _POSITION_ADJUSTABLE_STATES

    def adjust_position(self, position: Vec2 | Vec3) -> Vec3:
        self.state = self.state.transition(
            _POSITION_ADJUSTABLE_STATES,
            State.POSITION_MODIFIED,
        )

        match position:
            case Vec2() as xy:
                self.position = Vec3(xy, self.position.z)
            case Vec3() as xyz:
                self.position = xyz

        return self.position

    def adjust_options(self, options: measurement.NozzleOptions):
        # TODO: Allow adjusting options during measuring pixels/mm
        self.state = self.state.transition(
            _POSITION_ADJUSTABLE_STATES,
            State.POSITION_MODIFIED,
        )
        self.options = options

    def confirm_measured_position(self) -> Vec3:
        self.state = self.state.transition(
            (State.POSITION_MEASURED, State.POSITION_MODIFIED),
            State.POSITION_CONFIRMED,
        )
        return self.position

    def confirm_manual_position(self) -> Vec3:
        self.state = self.state.transition(
            (State.POSITION_FAILED, State.POSITION_MODIFIED),
            State.POSITION_CONFIRMED,
        )
        return self.position

    def start_measuring_pixels_per_mm(self):
        self.state = self.state.transition(
            (State.POSITION_CONFIRMED, State.PIXELS_PER_MM_MEASURED, State.PIXELS_PER_MM_FAILED),
            State.MEASURING_PIXELS_PER_MM,
        )
        self.pixels_per_mm_result = None
        self.pixels_per_mm_result_image_url = None

    def finish_measuring_pixels_per_mm(self, result: measurement.ScalarResult):
        self.state.assert_in(State.MEASURING_PIXELS_PER_MM)
        self.pixels_per_mm_result = result

        match result:
            case Ok(measurement):
                self.pixels_per_mm = measurement.value
                self.state = State.PIXELS_PER_MM_MEASURED
                return True, measurement.image
            case Err(err):
                self.state = State.PIXELS_PER_MM_FAILED
                return False, err.image

    def confirm_measured_pixels_per_mm(self) -> float:
        self.state = self.state.transition(
            State.PIXELS_PER_MM_MEASURED,
            State.DONE,
            (
                is_ok(self.pixels_per_mm_result),
                "must have a valid pixel/mm result",
            ),
        )

        self.outcome = check.Outcome.COMPLETED

        return self.pixels_per_mm

    def confirm_manual_pixels_per_mm(self) -> float:
        self.state = self.state.transition(
            State.PIXELS_PER_MM_FAILED,
            State.DONE,
        )

        self.outcome = check.Outcome.COMPLETED

        return self.pixels_per_mm

    def skip(self):
        self.state = self.state.transition(State.STARTED, State.DONE)
        self.outcome = check.Outcome.SKIPPED
