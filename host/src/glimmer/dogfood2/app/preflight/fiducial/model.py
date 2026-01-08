# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.geometry import Vec2
from glimmer.common.result import Err, Ok, is_ok
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood2.app.job import Fiducial
from glimmer.dogfood2.app.preflight import measurement
from glimmer.dogfood2.app.preflight.check_model import BaseCheckModel
from glimmer.vision.timeline import ImageOrSupportsToImage


class State(StateEnum):
    INITIAL = enum.auto()
    """Not yet started"""

    PREPARED = enum.auto()
    """Waiting on operator to either:
        - skip altogether, if optional
        - begin measurement, if not
    """

    MOVING_TO_START = enum.auto()
    """Moving to the rough position"""

    MOVED_TO_START = enum.auto()
    """Finished moving to the rough position, ready to measure"""

    MEASURING = enum.auto()
    """Performing a vision-assisted measurement"""

    MEASURED = enum.auto()
    """Measured and pending operator confirmation"""

    FAILED = enum.auto()
    """Measurement failed"""

    MODIFIED = enum.auto()
    """Measurement failed, operator has changed the options, or jogged, awaiting operator action"""

    DONE = enum.auto()
    """Confirmed or skipped, if optional"""


_ADJUSTABLE_STATES = (State.MEASURED, State.MODIFIED, State.FAILED)


@dataclass(kw_only=True)
class Check(BaseCheckModel):
    fiducial: Final[Fiducial]
    on_done: Callable[[Check], None] | None = field(repr=False, default=None)

    initial_position: Vec2 = field(init=False)
    position: Vec2 = field(init=False)
    is_optional: bool = field(default=False, init=False)
    was_manual: bool = field(default=False, init=False)
    state: State = field(init=False, default=State.INITIAL)
    result: measurement.XYMeasureResult | None = field(init=False, default=None)

    def __post_init__(self):
        self.position = self.initial_position = self.fiducial.pose.world_position
        self.is_optional = self.fiducial.confirmed_position is not None

    @property
    def name(self):
        return self.fiducial.name

    @property
    def measured_position(self) -> Vec2 | None:
        if not is_ok(self.result):
            return None
        return self.result.value.value

    @property
    def options(self):
        return measurement.MeasureFiducialOptions(
            light_sensitivity=self.fiducial.light_sensitivity,
            diameter=self.fiducial.diameter,
            margin=self.fiducial.margin,
        )

    # TODO: Prepare/PREPARED might not actually be useful here?
    def prepare(self):
        self.state = State.PREPARED
        self.mark_started()

    def start_moving_to_start(self) -> Vec2:
        self.state = State.MOVING_TO_START
        return self.initial_position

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
        self.is_optional = False
        self.result = None
        return self.position

    def finish_measuring(self, result: measurement.XYMeasureResult) -> tuple[bool, Vec2, ImageOrSupportsToImage | None]:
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

    def adjust_options(self, options: measurement.MeasureFiducialOptions):
        self.state = self.state.transition(
            _ADJUSTABLE_STATES,
            State.MODIFIED,
        )

        self.fiducial.light_sensitivity = options.light_sensitivity
        self.fiducial.diameter = options.diameter
        self.fiducial.margin = options.margin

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

        return self._confirm()

    def confirm_manual(self) -> Vec2:
        self.state = self.state.transition(
            _ADJUSTABLE_STATES,
            State.DONE,
        )

        self.was_manual = True

        return self._confirm()

    def _confirm(self):
        self.fiducial.confirmed_position = self.position
        self.fiducial.is_position_confirmed = True
        self.mark_completed()
        self._notify_done()
        return self.position

    def skip(self):
        self.state = self.state.transition(
            State.PREPARED,
            State.DONE,
            (self.is_optional, "must be optional"),
        )
        self.mark_skipped()
        self._notify_done()

    def cancel(self):
        self.mark_cancelled()
        self._notify_done()

    def _notify_done(self):
        if self.on_done:
            self.on_done(self)
