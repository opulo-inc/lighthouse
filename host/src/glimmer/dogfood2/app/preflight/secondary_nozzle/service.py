# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec2, Vec3
from glimmer.dogfood2.app.preflight import measurement
from glimmer.dogfood2.app.preflight.check_repository import ICheckRepository

from .machine import IMachine
from .model import Check, State


@dataclass(kw_only=True, slots=True)
class Service:
    repository: Final[ICheckRepository[Check]]
    machine: Final[IMachine]
    on_done: Final[Callable[[], None]] | None = None

    def start(self):
        check = self.repository.get()
        machine = self.machine

        name = machine.get_secondary_nozzle_name()
        reference = machine.get_secondary_nozzle_reference_position()
        offset = machine.get_secondary_nozzle_offset()

        check.start(
            name=name,
            reference_position=reference,
            initial_offset=offset,
        )

    def move_to_reference(self):
        check = self.repository.get()
        reference_position = check.start_moving_to_reference()
        self.repository.save()

        self.machine.clear_secondary_nozzle_rotation()
        self.machine.move_secondary_nozzle_uncalibrated(reference_position)

        check.finish_moving_to_reference()
        self.repository.save()

    def measure(self):
        check = self.repository.get()
        machine = self.machine

        if check.state == State.STARTED:
            self.move_to_reference()

        position = check.start_measuring()
        self.repository.save()

        result = machine.measure_secondary_nozzle_position(
            starting_position=position,
            options=check.options,
        )

        _, position, _ = check.finish_measuring(result)
        self.repository.save()

        # move back to the starting position if needed
        self.machine.move_secondary_nozzle_uncalibrated(position)

    def adjust_position(self, position: Vec2 | Vec3):
        check = self.repository.get()
        position = check.adjust_position(position)
        self.machine.move_secondary_nozzle_uncalibrated(position)
        self.repository.save()

    def adjust_options(self, options: measurement.NozzleOptions):
        check = self.repository.get()
        check.adjust_options(options=options)
        self.repository.save()

    def confirm_measured(self):
        check = self.repository.get()
        confirmed_offset = check.confirm_measured()
        self._confirm(confirmed_offset)

    def confirm_manual(self):
        check = self.repository.get()
        confirmed_offset = check.confirm_manual()
        self._confirm(confirmed_offset)

    def _confirm(self, offset: Vec3):
        self.machine.confirm_secondary_nozzle_offset(offset)
        self.repository.save()
        self._notify_done()

    def skip(self):
        check = self.repository.get()
        check.skip()
        self.repository.save()
        self._notify_done()

    def _notify_done(self):
        if self.on_done is not None:
            self.on_done()
