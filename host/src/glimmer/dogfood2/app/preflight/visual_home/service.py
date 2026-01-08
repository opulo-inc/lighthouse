# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec2
from glimmer.dogfood2.app.preflight import measurement
from glimmer.dogfood2.app.preflight.check_repository import ICheckRepository

from .machine import IMachine
from .model import Check, State


@dataclass(kw_only=True, slots=True, repr=False, frozen=True)
class Service:
    repository: Final[ICheckRepository[Check]]
    machine: Final[IMachine]

    def prepare(self):
        check = self.repository.get()

        rough_position = self.machine.get_visual_home_position()
        was_previously_homed = self.machine.is_visually_homed()

        check.prepare(
            rough_position=rough_position,
            was_previously_homed=was_previously_homed,
        )

        self.repository.save()

    def move_to_start(self):
        check = self.repository.get()

        initial_position = check.start_moving_to_start()
        self.repository.save()

        self.machine.move_head_uncalibrated(initial_position)

        check.finish_moving_to_start()
        self.repository.save()

    def measure(self):
        check = self.repository.get()
        machine = self.machine

        if check.state == State.PREPARED:
            self.move_to_start()

        position = check.start_measuring()
        self.repository.save()

        result = machine.measure_visual_home_position(
            starting_position=position,
            options=check.options,
        )

        _, position, _ = check.finish_measuring(result)
        self.repository.save()

        # move back to the starting position if needed
        self.machine.move_head_uncalibrated(position)

    def adjust_position(self, position: Vec2):
        check = self.repository.get()
        check.adjust_position(position)
        self.machine.move_head_uncalibrated(position)
        self.repository.save()

    def adjust_options(self, options: measurement.MeasureFiducialOptions):
        check = self.repository.get()
        check.adjust_options(options=options)
        self.repository.save()

    def confirm_measured(self):
        check = self.repository.get()
        confirmed_position = check.confirm_measured()
        self.machine.confirm_visual_home_position(confirmed_position)
        self.repository.save()

    def confirm_manual(self):
        check = self.repository.get()
        confirmed_position = check.confirm_manual()
        self.machine.confirm_visual_home_position(confirmed_position)
        self.repository.save()

    def skip(self):
        check = self.repository.get()
        check.skip()
        self.repository.save()

    def cancel(self):
        check = self.repository.get()
        check.cancel()
        self.repository.save()
