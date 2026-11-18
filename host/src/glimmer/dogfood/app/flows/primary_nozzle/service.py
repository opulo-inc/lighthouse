# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.events import Emitter
from glimmer.common.geometry import Vec3
from glimmer.dogfood.app import settings as settingspkg
from glimmer.dogfood.common.wizard.model import StepOutcome

from .machine import IMachine
from .model import Flow, State


@dataclass(kw_only=True, slots=True)
class Service:
    machine: Final[IMachine]
    settings: Final[settingspkg.Service]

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
        machine = self.machine

        with self._mut() as flow:
            settings = self.settings.simplified()

            name = machine.get_primary_nozzle_name()
            reference = Vec3(
                settings.nominal_homing_fiducial_position,
                settings.workplane_z,
            )
            offset = Vec3(settings.left_nozzle_offset, 0)

            flow.name = name
            flow.reference_position = reference
            flow.initial_offset = offset
            flow.position = flow.initial_position
            flow.state = State.STARTED

            return flow

    def move_to_reference(self) -> Flow:
        with self._mut() as flow:
            flow.state = State.MOVING_TO_REFERENCE
            self.notify()

            self.machine.clear_primary_nozzle_rotation()
            self.machine.move_primary_nozzle_uncalibrated(flow.initial_position)

            flow.state = flow.state.transition(State.MOVING_TO_REFERENCE, State.PENDING)
            flow.position = flow.initial_position
            return flow

    def adjust_position(self, position: Vec3) -> Flow:
        with self._mut() as flow:
            flow.state.assert_in(State.PENDING)
            flow.position = position
            self.notify()

            self.machine.move_primary_nozzle_uncalibrated(position)

            return flow

    def confirm(self) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition(State.PENDING, State.DONE)
            flow.outcome = StepOutcome.COMPLETED

            settings = self.settings.simplified()
            settings.left_nozzle_offset = flow.offset.xy
            settings.workplane_z = flow.position.z
            self.settings.save(settings)

            self.machine.confirm_primary_nozzle_offset(flow.offset)

        self.on_done.emit(flow)

        return flow

    def skip(self) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition(State.STARTED, State.DONE)
            flow.outcome = StepOutcome.SKIPPED

        self.on_done.emit(flow)

        return flow
