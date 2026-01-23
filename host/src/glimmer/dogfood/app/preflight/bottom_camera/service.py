# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec2, Vec3
from glimmer.dogfood.app.managed_images import ImageSaver
from glimmer.dogfood.app.preflight import measurement
from glimmer.dogfood.app.preflight.check_repository import ICheckRepository

from .machine import IMachine
from .model import Check, State

type Repository = ICheckRepository[Check]


@dataclass(kw_only=True, slots=True)
class Service:
    check: Final[Repository]
    machine: Final[IMachine]
    image_saver: Final[ImageSaver | None] = None
    on_done: Final[Callable[[], None]] | None = None

    def start(self) -> Check:
        check = self.check.get()
        machine = self.machine

        position = machine.get_bottom_camera_position()
        pixels_per_mm = machine.get_bottom_camera_pixels_per_mm()

        check.start(
            position=position,
            pixels_per_mm=pixels_per_mm,
        )
        self.check.save()

        return check

    def move_to_initial(self) -> Check:
        check = self.check.get()
        start_position = check.start_moving_to_initial()
        self.check.save()

        self.machine.move_bottom_camera_nozzle(start_position)

        check.finish_moving_to_initial()
        self.check.save()

        return check

    def measure_position(self) -> Check:
        check = self.check.get()
        machine = self.machine

        if check.state == State.STARTED:
            self.move_to_initial()

        start_position = check.start_measuring_position()
        self.check.save()

        result = machine.measure_bottom_camera_position(
            starting_position=start_position.xy,
            options=check.options,
        )

        if self.image_saver:
            result = measurement.save_result_image(self.image_saver, result)

        _, position = check.finish_measuring_position(result)

        self.check.save()

        self.machine.move_bottom_camera_nozzle(position)

        return check

    def adjust_position(self, position: Vec2 | Vec3) -> Check:
        check = self.check.get()
        position = check.adjust_position(position)
        self.machine.move_bottom_camera_nozzle(position)
        self.check.save()
        return check

    def adjust_options(self, options: measurement.NozzleOptions) -> Check:
        check = self.check.get()
        check.adjust_options(options=options)
        self.check.save()
        return check

    def confirm_measured_position(self) -> Check:
        check = self.check.get()
        confirmed_position = check.confirm_measured_position()
        self.machine.confirm_bottom_camera_position(confirmed_position)
        self.check.save()
        return check

    def confirm_manual_position(self) -> Check:
        check = self.check.get()
        confirmed_position = check.confirm_manual_position()
        self.machine.confirm_bottom_camera_position(confirmed_position)
        self.check.save()
        return check

    def measure_pixels_per_mm(self) -> Check:
        check = self.check.get()
        machine = self.machine

        check.start_measuring_pixels_per_mm()
        self.check.save()

        result = machine.measure_bottom_camera_pixels_per_mm(
            starting_position=check.position.xy,
            options=check.options,
        )

        if self.image_saver:
            result = measurement.save_result_image(self.image_saver, result)

        check.finish_measuring_pixels_per_mm(result)

        self.check.save()

        # Move back to the central position after measuring.
        machine.move_bottom_camera_nozzle(check.position)

        return check

    def confirm_measured_pixels_per_mm(self) -> Check:
        check = self.check.get()
        pixels_per_mm = check.confirm_measured_pixels_per_mm()
        self.machine.confirm_bottom_camera_pixels_per_mm(pixels_per_mm)
        self.check.save()
        self._notify_done()
        return check

    def confirm_manual_pixels_per_mm(self) -> Check:
        check = self.check.get()
        pixels_per_mm = check.confirm_manual_pixels_per_mm()
        self.machine.confirm_bottom_camera_pixels_per_mm(pixels_per_mm)
        self.check.save()
        self._notify_done()
        return check

    def skip(self) -> Check:
        check = self.check.get()
        check.skip()
        self.check.save()
        self._notify_done()
        return check

    def _notify_done(self):
        if self.on_done:
            self.on_done()
