# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field

from glimmer.common.geometry import Vec2
from glimmer.common.result import Err, Ok, is_ok
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.preflight.common.step_observer import IStepObserver

from .values import MeasureFiducialOptions, XYMeasureResult


class State(StateEnum):
    INITIAL = enum.auto()
    """Not yet started"""

    PREPARED = enum.auto()
    """Waiting on operator to either:
        - skip altogether, if optional
        - begin measurement, if not
    """

    MOVING_TO_START = enum.auto()
    """Moving the head to the rough visual home position"""

    MOVED_TO_START = enum.auto()
    """Moved to start position, ready to start measuring"""

    MEASURING = enum.auto()
    """Performing a vision-assisted measurement"""

    MEASURED = enum.auto()
    """Measured and pending operator confirmation"""

    ERRORED = enum.auto()
    """Measurement failed"""

    MODIFIED = enum.auto()
    """Operator has changed position or options"""

    DONE = enum.auto()
    """Confirmed or skipped, if optional"""


_ADJUSTABLE_STATES = (State.MEASURED, State.MODIFIED, State.ERRORED)


@dataclass(kw_only=True, slots=True)
class CheckVisualHome:
    initial_position: Vec2 = Vec2()
    position: Vec2 = Vec2()

    options: MeasureFiducialOptions = field(default_factory=MeasureFiducialOptions)
    step_observer: IStepObserver | None = None

    is_optional: bool = field(default=False, init=False)
    was_skipped: bool = field(default=False, init=False)
    was_manual: bool = field(default=False, init=False)
    state: State = field(init=False, default=State.INITIAL)
    result: XYMeasureResult | None = field(init=False, default=None)

    @property
    def is_done(self):
        return self.state == State.DONE

    @property
    def measured_position(self) -> Vec2 | None:
        if not is_ok(self.result):
            return None
        return self.result.value.value

    def prepare(self, *, rough_position: Vec2, was_previously_homed: bool = False):
        self.is_optional = was_previously_homed
        self.initial_position = rough_position
        self.position = rough_position
        self.state = State.PREPARED

    def start_moving_to_start(self) -> Vec2:
        self.state = self.state.transition(
            ...,
            State.MOVING_TO_START,
        )
        self.position = self.initial_position
        assert self.position is not None
        return self.position

    def finish_moving_to_start(self):
        self.state = self.state.transition(
            State.MOVING_TO_START,
            State.MOVED_TO_START,
        )

    def start_measuring(self) -> Vec2:
        self.is_optional = False
        self.state = self.state.transition(
            (State.MOVED_TO_START, *_ADJUSTABLE_STATES),
            State.MEASURING,
        )
        self.result = None

        assert self.position is not None
        return self.position

    def finish_measuring(self, result: XYMeasureResult) -> tuple[bool, Vec2]:
        self.state.assert_in(State.MEASURING)

        self.result = result

        match result:
            case Ok(measurement):
                self.state = State.MEASURED
                self.position = measurement.value
                return True, self.position

            case Err():
                self.state = State.ERRORED
                return False, self.position

    def adjust_position(self, position: Vec2) -> Vec2:
        self.state = self.state.transition(
            _ADJUSTABLE_STATES,
            State.MODIFIED,
        )
        self.position = position
        return self.position

    def adjust_options(self, options: MeasureFiducialOptions):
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

        if self.step_observer:
            self.step_observer.on_complete()

        return self.position

    def confirm_manual(self) -> Vec2:
        self.state = self.state.transition(
            _ADJUSTABLE_STATES,
            State.DONE,
        )

        self.was_manual = True

        if self.step_observer:
            self.step_observer.on_complete()

        return self.position

    def skip(self):
        self.state = self.state.transition(
            State.PREPARED,
            State.DONE,
            (self.is_optional, "must be optional"),
        )
        self.was_skipped = True
        if self.step_observer:
            self.step_observer.on_skip()
