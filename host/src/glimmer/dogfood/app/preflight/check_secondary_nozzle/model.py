# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.geometry import Vec3
from glimmer.common.geometry.vec2 import Vec2
from glimmer.common.result import Err, Ok, is_ok
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.preflight.common.measurement import XYMeasureResult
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
class CheckSecondaryNozzle:
    name: str = "secondary"
    options: MeasureNozzleOptions = field(default_factory=MeasureNozzleOptions)

    reference_position: Vec3 = Vec3()
    """The position of the reference marker - typically, the bottom camera position at focal z"""

    initial_offset: Vec3 = Vec3()
    """The initial nozzle offset"""

    position: Vec3 = Vec3()
    """The current position of the head of the machine - not the nozzle"""

    step_observer: IStepObserver | None = None

    state: State = field(init=False, default=State.INITIAL)
    was_skipped: bool = field(init=False, default=False)
    was_manual: bool = field(init=False, default=False)
    result: XYMeasureResult | None = field(init=False, default=None)

    @property
    def is_done(self):
        return self.state == State.DONE

    @property
    def offset(self) -> Vec3:
        return self.reference_position - self.position

    @property
    def initial_position(self) -> Vec3:
        return self.reference_position - self.initial_offset

    def prepare(self, *, name: str, reference_position: Vec3, initial_offset: Vec3):
        self.name = name
        self.initial_offset = initial_offset
        self.reference_position = reference_position
        self.position = reference_position - initial_offset
        self.state = State.PREPARED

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
        return self.position

    def finish_measuring(self, result: XYMeasureResult) -> tuple[bool, Vec3]:
        self.state.assert_in(State.MEASURING)
        self.result = result

        match result:
            case Ok(measurement):
                self.state = State.MEASURED
                self.position = Vec3(measurement.value, self.position.z)
                return True, self.position
            case Err():
                self.state = State.FAILED
                return False, self.position

    def adjust_position(self, position: Vec2 | Vec3) -> Vec3:
        self.state = self.state.transition(_ADJUSTABLE_STATES, State.MODIFIED)
        match position:
            case Vec2() as xy:
                self.position = Vec3(xy, self.position.z)
            case Vec3() as xyz:
                self.position = xyz
        return self.position

    def adjust_options(self, options: MeasureNozzleOptions):
        self.state = self.state.transition(_ADJUSTABLE_STATES, State.MODIFIED)
        self.options = options

    def confirm_measured(self) -> Vec3:
        self.state = self.state.transition(
            State.MEASURED,
            State.DONE,
            ((is_ok(self.result), "must have a valid measurement"),),
        )

        self.was_manual = False

        if self.step_observer:
            self.step_observer.on_complete()

        return self.offset

    def confirm_manual(self) -> Vec3:
        self.state = self.state.transition(
            (State.MODIFIED, State.MEASURED),
            State.DONE,
        )

        self.was_manual = True

        if self.step_observer:
            self.step_observer.on_complete()

        return self.offset

    def skip(self):
        self.state = self.state.transition(State.PREPARED, State.DONE)
        self.was_skipped = True
        if self.step_observer:
            self.step_observer.on_skip()
