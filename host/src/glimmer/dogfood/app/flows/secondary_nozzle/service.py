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
from glimmer.dogfood.common.wizard.model import StepOutcome

from .machine import IMachine
from .model import ADJUSTABLE_STATES, Flow, State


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
            machine = self.machine
            settings = self.settings.simplified()

            name = machine.get_secondary_nozzle_name()
            reference = Vec3(settings.bottom_camera_position, settings.bottom_camera_focal_z)
            offset = Vec3(settings.right_nozzle_offset, 0)

            flow.state = flow.state.transition(State.INITIAL, State.STARTED)
            flow.name = name
            flow.initial_offset = offset
            flow.reference_position = reference
            flow.position = flow.initial_position

            return flow

    def move_to_reference(self) -> Flow:
        with self._mut() as flow:
            flow.state = State.MOVING_TO_REFERENCE
            position = flow.initial_position

            self.notify()

            self.machine.clear_secondary_nozzle_rotation()
            self.machine.move_secondary_nozzle_uncalibrated(position)

            flow.state = flow.state.transition(State.MOVING_TO_REFERENCE, State.MOVED_TO_REFERENCE)
            flow.position = position

            return flow

    def measure(self) -> Flow:
        with self._mut() as flow:
            if flow.state == State.STARTED:
                self.move_to_reference()

            flow.state = flow.state.transition(
                (
                    State.MOVED_TO_REFERENCE,
                    *ADJUSTABLE_STATES,
                ),
                State.MEASURING,
            )
            flow.result = None
            position = flow.position

            self.notify()

            result = self.machine.measure_secondary_nozzle_position(
                starting_position=position,
                options=flow.options,
            )
            result = measurement.save_result_image(
                self.images,
                result,
            )

            flow.state.assert_in(State.MEASURING)
            flow.result = result

            match result:
                case Ok(m):
                    flow.state = State.MEASURED
                    flow.position = Vec3(m.value, flow.position.z)
                case Err():
                    flow.state = State.FAILED

            self.notify()

            # move back to the starting position if needed
            self.machine.move_secondary_nozzle_uncalibrated(flow.position)

        return flow

    def adjust_position(self, position: Vec2 | Vec3) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition(ADJUSTABLE_STATES, State.MODIFIED)
            match position:
                case Vec2() as xy:
                    flow.position = Vec3(xy, flow.position.z)
                case Vec3() as xyz:
                    flow.position = xyz

            self.notify()

            self.machine.move_secondary_nozzle_uncalibrated(flow.position)

            return flow

    def adjust_options(self, options: measurement.NozzleOptions) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition(ADJUSTABLE_STATES, State.MODIFIED)
            flow.options = options
            return flow

    def confirm_measured(self) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition(
                State.MEASURED,
                State.DONE,
                ((is_ok(flow.result), "must have a valid measurement"),),
            )
            flow.was_manual = False
            flow.outcome = StepOutcome.COMPLETED

            self._save_offset(flow.offset)

        self.on_done.emit(flow)
        return flow

    def confirm_manual(self) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition(
                (State.MODIFIED, State.MEASURED),
                State.DONE,
            )
            flow.was_manual = True
            flow.outcome = StepOutcome.COMPLETED
            self._save_offset(flow.offset)

        self.on_done.emit(flow)
        return flow

    def _save_offset(self, confirmed_offset: Vec3):
        self.machine.confirm_secondary_nozzle_offset(confirmed_offset)

        settings = self.settings.simplified()
        settings.right_nozzle_offset = confirmed_offset.xy
        self.settings.save(settings)

    def skip(self) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition(State.STARTED, State.DONE)
            flow.outcome = StepOutcome.SKIPPED

        self.on_done.emit(flow)
        return flow
