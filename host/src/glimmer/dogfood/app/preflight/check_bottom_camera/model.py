# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field

from glimmer.common.geometry import Vec2, Vec3
from glimmer.common.result import Err, Ok, is_ok
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.preflight.common.measurement import ScalarMeasureResult, XYMeasureResult
from glimmer.dogfood.app.preflight.common.step_observer import IStepObserver

from .values import MeasureNozzleOptions


class State(StateEnum):
    INITIAL = enum.auto()
    """Not yet started"""

    PREPARED = enum.auto()
    """Waiting on operator to either:
        - skip altogether, if optional
        - move to start location, if not
    """

    MOVING_TO_START = enum.auto()
    """Moving the nozzle to the start position"""

    MOVED_TO_START = enum.auto()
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


@dataclass(kw_only=True, slots=True)
class CheckBottomCamera:
    options: MeasureNozzleOptions = field(default_factory=MeasureNozzleOptions)

    initial_position: Vec3 = field(default_factory=Vec3)
    position: Vec3 = field(default_factory=Vec3)
    """Bottom position of the camera, Z is the focal Z"""

    initial_pixels_per_mm: float = field(default=1)
    pixels_per_mm: float = field(default=1)

    step_observer: IStepObserver | None = None

    state: State = field(init=False, default=State.INITIAL)
    was_skipped: bool = field(init=False, default=False)

    position_result: XYMeasureResult | None = field(init=False, default=None)
    pixels_per_mm_result: ScalarMeasureResult | None = field(init=False, default=None)

    @property
    def is_done(self):
        return self.state == State.DONE

    @property
    def measured_position(self) -> None | Vec3:
        if not is_ok(self.position_result):
            return None
        return Vec3(self.position_result.value.value, self.position.z)

    def prepare(self, *, position: Vec3, pixels_per_mm: float):
        self.initial_position = self.position = position
        self.initial_pixels_per_mm = self.pixels_per_mm = pixels_per_mm
        self.state = State.PREPARED

    def start_moving_to_start(self) -> Vec3:
        self.state = State.MOVING_TO_START
        return self.position

    def finish_moving_to_start(self):
        self.state = self.state.transition(
            State.MOVING_TO_START,
            State.MOVED_TO_START,
        )
        self.position = self.position

    def start_measuring_position(self) -> Vec3:
        self.state = self.state.transition(
            (
                State.MOVED_TO_START,
                *_POSITION_ADJUSTABLE_STATES,
            ),
            State.MEASURING_POSITION,
        )
        self.position_result = None
        return self.position

    def finish_measuring_position(self, result: XYMeasureResult) -> tuple[bool, Vec3]:
        self.state.assert_in(State.MEASURING_POSITION)
        self.position_result = result

        match result:
            case Ok(measurement):
                self.state = State.POSITION_MEASURED
                self.position = Vec3(measurement.value, self.position.z)
                return True, self.position
            case Err():
                self.state = State.POSITION_FAILED
                return False, self.position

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

    def adjust_options(self, options: MeasureNozzleOptions):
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

    def finish_measuring_pixels_per_mm(self, result: ScalarMeasureResult):
        self.state.assert_in(State.MEASURING_PIXELS_PER_MM)
        self.pixels_per_mm_result = result

        match result:
            case Ok(measurement):
                self.pixels_per_mm = measurement.value
                self.state = State.PIXELS_PER_MM_MEASURED
                return True
            case Err():
                self.state = State.PIXELS_PER_MM_FAILED
                return False

    def confirm_measured_pixels_per_mm(self) -> float:
        self.state = self.state.transition(
            State.PIXELS_PER_MM_MEASURED,
            State.DONE,
            (
                is_ok(self.pixels_per_mm_result),
                "must have a valid pixel/mm result",
            ),
        )

        self._complete()

        return self.pixels_per_mm

    def confirm_manual_pixels_per_mm(self) -> float:
        self.state = self.state.transition(
            State.PIXELS_PER_MM_FAILED,
            State.DONE,
        )

        self._complete()

        return self.pixels_per_mm

    def _complete(self):
        if self.step_observer:
            self.step_observer.on_complete()

    def skip(self):
        self.state = self.state.transition(State.PREPARED, State.DONE)

        self.was_skipped = True

        if self.step_observer:
            self.step_observer.on_skip()
