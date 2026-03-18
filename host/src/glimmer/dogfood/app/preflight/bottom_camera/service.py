# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec2, Vec3
from glimmer.dogfood.app.calibration import Calibration
from glimmer.dogfood.app.managed_images.store import SupportsSaveImage
from glimmer.dogfood.app.preflight import measurement
from glimmer.dogfood.common.datastore import IDatastore

from .machine import IMachine
from .model import Check, State


@dataclass(kw_only=True, slots=True)
class Service:
    store: Final[IDatastore]
    images: Final[SupportsSaveImage]
    machine: Final[IMachine]
    on_done: Final[Callable[[], None]] | None = None

    def get(self) -> Check:
        with self.store.reader() as s:
            return s.get(Check)

    def start(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)
            cal = s.get(Calibration)

            check.start(
                position=cal.bottom_camera_position,
                pixels_per_mm=cal.bottom_camera_pixels_per_mm,
            )
            s.save(check)

            return check

    def move_to_initial(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)

            start_position = check.start_moving_to_initial()
            s.save(check)

            self.machine.move_bottom_camera_nozzle(start_position)

            check.finish_moving_to_initial()
            s.save(check)

            return check

    def measure_position(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)

            if check.state == State.STARTED:
                check = self.move_to_initial()
                s.save(check)

            start_position = check.start_measuring_position()
            s.save(check)

            result = self.machine.measure_bottom_camera_position(
                starting_position=start_position.xy,
                options=check.options,
            )

            result = measurement.save_result_image(
                self.images,
                result,
            )

            _, position = check.finish_measuring_position(result)
            s.save(check)

            self.machine.move_bottom_camera_nozzle(position)

            return check

    def adjust_position(self, position: Vec2 | Vec3) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)

            position = check.adjust_position(position)

            self.machine.move_bottom_camera_nozzle(position)
            s.save(check)

            return check

    def adjust_options(self, options: measurement.NozzleOptions) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)

            check.adjust_options(options=options)
            s.save(check)

            return check

    def confirm_measured_position(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)

            confirmed_position = check.confirm_measured_position()
            s.save(check)

            self._save_position(confirmed_position)

            return check

    def confirm_manual_position(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)

            confirmed_position = check.confirm_manual_position()
            s.save(check)

            self._save_position(confirmed_position)

            return check

    def _save_position(self, position: Vec3):
        self.machine.confirm_bottom_camera_position(position)

        with self.store.writer() as s:
            cal = s.get(Calibration)
            cal.bottom_camera_position = position
            s.save(cal)

    def measure_pixels_per_mm(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)

            check.start_measuring_pixels_per_mm()
            s.save(check)

            result = self.machine.measure_bottom_camera_pixels_per_mm(
                starting_position=check.position.xy,
                options=check.options,
            )

            result = measurement.save_result_image(
                self.images,
                result,
            )

            check.finish_measuring_pixels_per_mm(result)
            s.save(check)

            # Move back to the central position after measuring.
            self.machine.move_bottom_camera_nozzle(check.position)

            return check

    def confirm_measured_pixels_per_mm(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)

            pixels_per_mm = check.confirm_measured_pixels_per_mm()
            s.save(check)

            self._save_pixels_per_mm(pixels_per_mm)

        self._notify_done()
        return check

    def confirm_manual_pixels_per_mm(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)

            pixels_per_mm = check.confirm_manual_pixels_per_mm()
            s.save(check)

            self._save_pixels_per_mm(pixels_per_mm)

        self._notify_done()
        return check

    def _save_pixels_per_mm(self, pixels_per_mm: float):
        self.machine.confirm_bottom_camera_pixels_per_mm(pixels_per_mm)

        with self.store.writer() as s:
            cal = s.get(Calibration)
            cal.bottom_camera_pixels_per_mm = pixels_per_mm
            s.save(cal)

    def skip(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)
            check.skip()
            s.save(check)

        self._notify_done()
        return check

    def _notify_done(self):
        if self.on_done:
            self.on_done()
