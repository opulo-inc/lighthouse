# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec3
from glimmer.dogfood2.app.preflight.common.check_repository import ICheckRepository

from .machine import IMachine
from .model import Check


@dataclass(kw_only=True, slots=True)
class Service:
    repository: Final[ICheckRepository[Check]]
    machine: Final[IMachine]

    def prepare(self):
        check = self.repository.get()
        machine = self.machine

        name = machine.get_primary_nozzle_name()
        reference = machine.get_primary_nozzle_reference_position()
        offset = machine.get_primary_nozzle_offset()

        check.prepare(
            name=name,
            reference_position=reference,
            initial_offset=offset,
        )
        self.repository.save()

    def move_to_reference(self):
        check = self.repository.get()
        position = check.start_moving_to_reference()
        self.repository.save()

        self.machine.clear_primary_nozzle_rotation()
        self.machine.move_primary_nozzle_uncalibrated(position)

        check.finish_moving_to_reference()
        self.repository.save()

    def adjust_position(self, position: Vec3):
        check = self.repository.get()
        check.adjust_position(position)
        self.machine.move_primary_nozzle_uncalibrated(position)
        self.repository.save()

    def confirm(self):
        check = self.repository.get()
        check.confirm()
        self.machine.confirm_primary_nozzle_offset(check.offset)
        self.repository.save()

    def skip(self):
        check = self.repository.get()
        check.skip()
        self.repository.save()

    def cancel(self):
        check = self.repository.get()
        check.cancel()
        self.repository.save()
