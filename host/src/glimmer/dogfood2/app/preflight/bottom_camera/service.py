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

        position = machine.get_bottom_camera_position()
        pixels_per_mm = machine.get_bottom_camera_pixels_per_mm()

        check.start(
            position=position,
            pixels_per_mm=pixels_per_mm,
        )
        self.repository.save()

    def move_to_initial(self):
        check = self.repository.get()
        start_position = check.start_moving_to_initial()
        self.repository.save()

        self.machine.move_bottom_camera_nozzle(start_position)

        check.finish_moving_to_initial()
        self.repository.save()

    def measure_position(self):
        check = self.repository.get()
        machine = self.machine

        if check.state == State.STARTED:
            self.move_to_initial()

        start_position = check.start_measuring_position()
        self.repository.save()

        result = machine.measure_bottom_camera_position(
            starting_position=start_position.xy,
            options=check.options,
        )

        _, position, _ = check.finish_measuring_position(result)
        self.repository.save()

        self.machine.move_bottom_camera_nozzle(position)

    def adjust_position(self, position: Vec2 | Vec3):
        check = self.repository.get()
        position = check.adjust_position(position)
        self.machine.move_bottom_camera_nozzle(position)
        self.repository.save()

    def adjust_options(self, options: measurement.NozzleOptions):
        check = self.repository.get()
        check.adjust_options(options=options)
        self.repository.save()

    def confirm_measured_position(self):
        check = self.repository.get()
        confirmed_position = check.confirm_measured_position()
        self.machine.confirm_bottom_camera_position(confirmed_position)
        self.repository.save()

    def confirm_manual_position(self):
        check = self.repository.get()
        confirmed_position = check.confirm_manual_position()
        self.machine.confirm_bottom_camera_position(confirmed_position)
        self.repository.save()

    def measure_pixels_per_mm(self):
        check = self.repository.get()
        machine = self.machine

        check.start_measuring_pixels_per_mm()
        self.repository.save()

        result = machine.measure_bottom_camera_pixels_per_mm(
            starting_position=check.position.xy,
            options=check.options,
        )

        check.finish_measuring_pixels_per_mm(result)
        self.repository.save()

        # Move back to the central position after measuring.
        machine.move_bottom_camera_nozzle(check.position)

    def confirm_measured_pixels_per_mm(self):
        check = self.repository.get()
        pixels_per_mm = check.confirm_measured_pixels_per_mm()
        self.machine.confirm_bottom_camera_pixels_per_mm(pixels_per_mm)
        self.repository.save()
        self._notify_done()

    def confirm_manual_pixels_per_mm(self):
        check = self.repository.get()
        pixels_per_mm = check.confirm_manual_pixels_per_mm()
        self.machine.confirm_bottom_camera_pixels_per_mm(pixels_per_mm)
        self.repository.save()
        self._notify_done()

    def skip(self):
        check = self.repository.get()
        check.skip()
        self.repository.save()
        self._notify_done()

    def _notify_done(self):
        if self.on_done:
            self.on_done()
