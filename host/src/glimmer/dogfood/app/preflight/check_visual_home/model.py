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

    MODIFIED = enum.auto()
    """Measurement failed, operator has changed the options, or jogged, awaiting operator action"""

    DONE = enum.auto()
    """Confirmed or skipped, if optional"""


@dataclass(kw_only=True, slots=True)
class CheckVisualHome:
    rough_position: Vec2 | None = field(default=None)
    initial_position: Vec2 | None = field(default=None)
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

    def prepare(self, *, rough_position: Vec2, was_previously_homed: bool = False):
        self.is_optional = was_previously_homed
        self.rough_position = rough_position
        self.initial_position = rough_position
        self.state = State.PREPARED

    def start_moving_to_start(self):
        self.state = State.MOVING_TO_START

    def finish_moving_to_start(self):
        self.state = self.state.transition(
            State.MOVING_TO_START,
            State.MOVED_TO_START,
        )

    def start_measuring(self):
        self.is_optional = False
        self.state = self.state.transition(
            (State.MOVED_TO_START, State.MEASURED, State.MODIFIED),
            State.MEASURING,
        )
        self.result = None

    def finish_measuring(self, result: XYMeasureResult):
        self.state.assert_in(State.MEASURING)
        self.result = result

        match result:
            case Ok(measurement):
                self.state = State.MEASURED
                self.initial_position = measurement.value
                return True
            case Err():
                self.state = State.MODIFIED
                return False

    def adjust_position(self, position: Vec2):
        self.state = self.state.transition(
            (State.MEASURED, State.MODIFIED),
            State.MODIFIED,
        )
        self.initial_position = position

    def adjust_options(self, options: MeasureFiducialOptions):
        self.state = self.state.transition(
            (State.MEASURED, State.MODIFIED),
            State.MODIFIED,
        )
        self.options = options

    def confirm_measured(self) -> Vec2:
        self.state = self.state.transition(
            State.MEASURED,
            State.DONE,
            (
                (is_ok(self.result), "must have a valid measurement"),
                (self.initial_position is not None, "must have valid position"),
            ),
        )

        self.was_manual = False

        if self.step_observer:
            self.step_observer.on_complete()

        # This is always true because of the state.transition above
        assert self.initial_position is not None
        return self.initial_position

    def confirm_manual(self) -> Vec2:
        self.state = self.state.transition(
            (State.MODIFIED, State.MEASURED),
            State.DONE,
            (self.initial_position is not None, "must have valid position"),
        )

        self.was_manual = True

        if self.step_observer:
            self.step_observer.on_complete()

        # This is always true because of the state.transition above
        assert self.initial_position is not None
        return self.initial_position

    def skip(self):
        self.state = self.state.transition(
            State.PREPARED,
            State.DONE,
            (self.is_optional, "must be optional"),
        )
        self.was_skipped = True
        if self.step_observer:
            self.step_observer.on_skip()
