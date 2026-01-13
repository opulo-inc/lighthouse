# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import ClassVar

from glimmer.common.geometry import Vec2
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
        - begin measurement, if not
    """

    MOVING_TO_INITIAL = enum.auto()
    """Moving the head to the rough visual home position"""

    MOVED_TO_INITIAL = enum.auto()
    """Moved to start position, ready to start measuring"""

    MEASURING = enum.auto()
    """Performing a vision-assisted measurement"""

    MEASURED = enum.auto()
    """Measured and pending operator confirmation"""

    FAILED = enum.auto()
    """Measurement failed"""

    MODIFIED = enum.auto()
    """Operator has changed position or options"""

    DONE = enum.auto()
    """Confirmed or skipped, if optional"""


_ADJUSTABLE_STATES = (State.MEASURED, State.MODIFIED, State.FAILED)


@dataclass(kw_only=True, slots=True)
class Check(check.Check):
    NAME: ClassVar[str] = "visual_home"

    initial_position: Vec2 = Vec2()
    position: Vec2 = Vec2()

    options: measurement.FiducialOptions = field(default_factory=measurement.FiducialOptions)

    is_optional: bool = field(default=False, init=False)
    was_manual: bool = field(default=False, init=False)
    state: State = field(init=False, default=State.INITIAL)
    result: measurement.XYResult | None = field(init=False, default=None)
    result_image_url: str | None = field(init=False, default=None)

    @property
    def measured_position(self) -> Vec2 | None:
        if not is_ok(self.result):
            return None
        return self.result.value.value

    def start(self, *, rough_position: Vec2, was_previously_homed: bool = False):
        self.state = self.state.transition(State.INITIAL, State.STARTED)
        self.is_optional = was_previously_homed
        self.initial_position = rough_position
        self.position = rough_position

    def start_moving_to_initial(self) -> Vec2:
        self.state = self.state.transition(
            ...,
            State.MOVING_TO_INITIAL,
        )
        self.position = self.initial_position
        assert self.position is not None
        return self.position

    def finish_moving_to_initial(self):
        self.state = self.state.transition(
            State.MOVING_TO_INITIAL,
            State.MOVED_TO_INITIAL,
        )

    def start_measuring(self) -> Vec2:
        self.is_optional = False
        self.state = self.state.transition(
            (State.MOVED_TO_INITIAL, *_ADJUSTABLE_STATES),
            State.MEASURING,
        )
        self.result = None
        self.result_image_url = None

        assert self.position is not None
        return self.position

    def finish_measuring(self, result: measurement.XYResult) -> tuple[bool, Vec2, ImageOrSupportsToImage | None]:
        self.state.assert_in(State.MEASURING)

        self.result = result

        match result:
            case Ok(measurement):
                self.state = State.MEASURED
                self.position = measurement.value
                return True, self.position, measurement.image

            case Err(err):
                self.state = State.FAILED
                return False, self.position, err.image

    def adjust_position(self, position: Vec2) -> Vec2:
        self.state = self.state.transition(
            _ADJUSTABLE_STATES,
            State.MODIFIED,
        )
        self.position = position
        return self.position

    def adjust_options(self, options: measurement.FiducialOptions):
        self.state = self.state.transition(
            _ADJUSTABLE_STATES,
            State.MODIFIED,
        )
        self.options = options

    def confirm_measured(self) -> Vec2:
        self.state = self.state.transition(
            State.MEASURED,
            State.DONE,
            (
                (is_ok(self.result), "must have a valid measurement"),
                (self.measured_position is not None, "must have valid measured position"),
            ),
        )

        self.was_manual = False

        self.outcome = check.Outcome.COMPLETED

        return self.position

    def confirm_manual(self) -> Vec2:
        self.state = self.state.transition(
            _ADJUSTABLE_STATES,
            State.DONE,
        )

        self.was_manual = True

        self.outcome = check.Outcome.COMPLETED

        return self.position

    def skip(self):
        self.state = self.state.transition(
            State.STARTED,
            State.DONE,
            (self.is_optional, "must be optional"),
        )

        self.outcome = check.Outcome.SKIPPED
