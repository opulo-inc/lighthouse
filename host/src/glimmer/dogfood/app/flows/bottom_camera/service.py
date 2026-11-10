# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.events import Emitter
from glimmer.common.geometry import Vec2, Vec3
from glimmer.common.result import Err, Ok, is_ok
from glimmer.dogfood.app import managed_images
from glimmer.dogfood.app import settings as settingspkg
from glimmer.dogfood.app.checks import measurement

from .machine import IMachine
from .model import POSITION_ADJUSTABLE_STATES, Flow, State, StepOutcome


@dataclass(kw_only=True, slots=True)
class Service:
    machine: Final[IMachine]
    settings: Final[settingspkg.Service]
    images: Final[managed_images.IWriter]

    on_changed: Final[Emitter[Flow]] = field(default_factory=Emitter)
    on_done: Final[Emitter[Flow]] = field(default_factory=Emitter)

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

            position = Vec3(settings.bottom_camera_position, settings.bottom_camera_focal_z)
            pixels_per_mm = settings.bottom_camera_pixels_per_mm

            flow.state = flow.state.transition(State.INITIAL, State.STARTED)
            flow.initial_position = flow.position = position
            flow.initial_pixels_per_mm = flow.pixels_per_mm = pixels_per_mm

            return flow

    def move_to_initial(self) -> Flow:
        with self._mut() as flow:
            flow.state = State.MOVING_TO_INITIAL
            self.notify()

            self.machine.move_bottom_camera_nozzle(flow.position)

            flow.state = flow.state.transition(
                State.MOVING_TO_INITIAL,
                State.MOVED_TO_INITIAL,
            )
            return flow

    def measure_position(self) -> Flow:
        with self._mut() as flow:
            if flow.state == State.STARTED:
                self.move_to_initial()

            flow.state = flow.state.transition(
                (
                    State.MOVED_TO_INITIAL,
                    *POSITION_ADJUSTABLE_STATES,
                ),
                State.MEASURING_POSITION,
            )
            flow.position_result = None
            self.notify()

            result = self.machine.measure_bottom_camera_position(
                starting_position=flow.position.xy,
                options=flow.options,
            )
            result = measurement.save_result_image(
                self.images,
                result,
            )

            flow.state.assert_in(State.MEASURING_POSITION)
            flow.position_result = result

            match result:
                case Ok(m):
                    flow.state = State.POSITION_MEASURED
                    flow.position = Vec3(m.value, flow.position.z)
                case Err():
                    flow.state = State.POSITION_FAILED

            self.notify()

            self.machine.move_bottom_camera_nozzle(flow.position)

            return flow

    def adjust_position(self, position: Vec2 | Vec3) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition(
                POSITION_ADJUSTABLE_STATES,
                State.POSITION_MODIFIED,
            )

            match position:
                case Vec2() as xy:
                    flow.position = Vec3(xy, flow.position.z)
                case Vec3() as xyz:
                    flow.position = xyz

            self.notify()

            self.machine.move_bottom_camera_nozzle(flow.position)

            return flow

    def adjust_options(self, options: measurement.NozzleOptions) -> Flow:
        with self._mut() as flow:
            # TODO: Allow adjusting options during measuring pixels/mm
            flow.state = flow.state.transition(
                POSITION_ADJUSTABLE_STATES,
                State.POSITION_MODIFIED,
            )
            flow.options = options
            return flow

    def confirm_measured_position(self) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition(
                (State.POSITION_MEASURED, State.POSITION_MODIFIED),
                State.POSITION_CONFIRMED,
            )
            self._save_position(flow.position)
            return flow

    def confirm_manual_position(self) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition(
                (State.POSITION_FAILED, State.POSITION_MODIFIED),
                State.POSITION_CONFIRMED,
            )
            self._save_position(flow.position)
            return flow

    def _save_position(self, position: Vec3):
        self.machine.confirm_bottom_camera_position(position)

        settings = self.settings.simplified()
        settings.bottom_camera_position = position.xy
        settings.bottom_camera_focal_z = position.z
        self.settings.save(settings)

    def measure_pixels_per_mm(self) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition(
                (State.POSITION_CONFIRMED, State.PIXELS_PER_MM_MEASURED, State.PIXELS_PER_MM_FAILED),
                State.MEASURING_PIXELS_PER_MM,
            )
            flow.pixels_per_mm_result = None
            self.notify()

            result = self.machine.measure_bottom_camera_pixels_per_mm(
                starting_position=flow.position.xy,
                options=flow.options,
            )
            result = measurement.save_result_image(
                self.images,
                result,
            )

            flow.state.assert_in(State.MEASURING_PIXELS_PER_MM)
            flow.pixels_per_mm_result = result

            match result:
                case Ok(m):
                    flow.pixels_per_mm = m.value
                    flow.state = State.PIXELS_PER_MM_MEASURED
                case Err():
                    flow.state = State.PIXELS_PER_MM_FAILED

            self.notify()

            # Move back to the central position after measuring.
            self.machine.move_bottom_camera_nozzle(flow.position)

            return flow

    def confirm_measured_pixels_per_mm(self) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition(
                State.PIXELS_PER_MM_MEASURED,
                State.DONE,
                (
                    is_ok(flow.pixels_per_mm_result),
                    "must have a valid pixel/mm result",
                ),
            )
            flow.outcome = StepOutcome.COMPLETED
            self._save_pixels_per_mm(flow.pixels_per_mm)

        self.on_done.emit(flow)
        return flow

    def confirm_manual_pixels_per_mm(self) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition(
                State.PIXELS_PER_MM_FAILED,
                State.DONE,
            )
            flow.outcome = StepOutcome.COMPLETED
            self._save_pixels_per_mm(flow.pixels_per_mm)

        self.on_done.emit(flow)
        return flow

    def _save_pixels_per_mm(self, pixels_per_mm: float):
        self.machine.confirm_bottom_camera_pixels_per_mm(pixels_per_mm)

        settings = self.settings.simplified()
        settings.bottom_camera_pixels_per_mm = pixels_per_mm
        self.settings.save(settings)

    def skip(self) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition(State.STARTED, State.DONE)
            flow.outcome = StepOutcome.SKIPPED

        self.on_done.emit(flow)
        return flow
