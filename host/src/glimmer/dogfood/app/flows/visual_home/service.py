# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.events import Emitter
from glimmer.common.geometry import Vec2
from glimmer.common.result import Err, Ok, is_ok
from glimmer.dogfood.app import managed_images
from glimmer.dogfood.app import settings as settingspkg
from glimmer.dogfood.app.checks import measurement
from glimmer.dogfood.common.wizard.model import StepOutcome

from .machine import IMachine
from .model import ADJUSTABLE_STATES, Flow, State


@dataclass(kw_only=True, slots=True, repr=False)
class Service:
    settings: Final[settingspkg.Service]
    machine: Final[IMachine]
    images: Final[managed_images.IWriter]

    on_changed: Final[Emitter[Flow]] = field(default_factory=Emitter, repr=False)
    on_done: Final[Emitter[Flow]] = field(default_factory=Emitter, repr=False)

    _flow: Flow = field(default_factory=Flow, init=False)

    def get(self) -> Flow:
        return self._flow

    @contextmanager
    def _mut(self) -> Generator[Flow]:
        yield self._flow
        self.notify()

    def notify(self):
        self.on_changed.emit(self._flow)

    def reset(self):
        self._flow = Flow()
        self.notify()

    def start(self) -> Flow:
        with self._mut() as flow:
            settings = self.settings.simplified()

            rough_position = settings.homing_fiducial_hunt_position
            is_homed = self.machine.is_visually_homed()

            flow.state = flow.state.transition(State.INITIAL, State.STARTED)
            flow.is_optional = is_homed
            flow.initial_position = rough_position
            flow.position = rough_position
            flow.options = measurement.FiducialOptions(
                light_sensitivity=settings.homing_fiducial_light_sensitivity,
                diameter=settings.homing_fiducial_diameter,
                margin=settings.homing_fiducial_margin,
            )

            return flow

    def move_to_initial(self) -> Flow:
        with self._mut() as flow:
            flow.state = State.MOVING_TO_INITIAL
            flow.position = flow.initial_position
            self.notify()

            self.machine.move_head_uncalibrated(flow.position)

            flow.state = flow.state.transition(
                State.MOVING_TO_INITIAL,
                State.MOVED_TO_INITIAL,
            )
            return flow

    def measure(self) -> Flow:
        with self._mut() as flow:
            if flow.state == State.STARTED:
                self.move_to_initial()

            flow.state = flow.state.transition(
                (State.MOVED_TO_INITIAL, *ADJUSTABLE_STATES),
                State.MEASURING,
            )
            flow.is_optional = False
            flow.home_result = None
            self.notify()

            result = self.machine.measure_visual_home_position(
                starting_position=flow.position,
                options=flow.options,
            )
            result = measurement.save_result_image(
                self.images,
                result,
            )

            flow.state.assert_in(State.MEASURING)
            flow.home_result = result

            match result:
                case Ok(m):
                    flow.state = State.MEASURED
                    flow.position = m.value
                case Err():
                    flow.state = State.FAILED

            self.notify()

            # move back to the starting position if needed
            self.machine.move_head_uncalibrated(flow.position)

            return flow

    def adjust_position(self, position: Vec2) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition(
                ADJUSTABLE_STATES,
                State.MODIFIED,
            )
            flow.position = position
            self.notify()

            self.machine.move_head_uncalibrated(flow.position)

            return flow

    def adjust_options(self, options: measurement.FiducialOptions) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition(
                ADJUSTABLE_STATES,
                State.MODIFIED,
            )
            flow.options = options
            return flow

    def _save_changes(self, flow: Flow):
        settings = self.settings.simplified()

        settings.homing_fiducial_hunt_position = flow.position
        settings.homing_fiducial_light_sensitivity = flow.options.light_sensitivity
        settings.homing_fiducial_diameter = flow.options.diameter
        settings.homing_fiducial_margin = flow.options.margin

        self.settings.save(settings)

        self.machine.confirm_visual_home_position(flow.position)

    def confirm_measured(self) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition(
                State.MEASURED,
                State.DONE,
                (
                    (is_ok(flow.home_result), "must have a valid measurement"),
                    (flow.measured_position is not None, "must have valid measured position"),
                ),
            )
            flow.was_manual = False
            flow.outcome = StepOutcome.COMPLETED
            self._save_changes(flow)

        self.on_done.emit(flow)

        return flow

    def confirm_manual(self) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition(
                ADJUSTABLE_STATES,
                State.DONE,
            )
            flow.was_manual = True
            flow.outcome = StepOutcome.COMPLETED
            self._save_changes(flow)

        self.on_done.emit(flow)

        return flow

    def skip(self) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition(
                State.STARTED,
                State.DONE,
                (flow.is_optional, "must be optional"),
            )
            flow.outcome = StepOutcome.SKIPPED

        self.on_done.emit(flow)
        return flow
