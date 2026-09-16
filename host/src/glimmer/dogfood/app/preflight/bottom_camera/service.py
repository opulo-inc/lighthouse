# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Final, Protocol

from glimmer.common.events import Emitter
from glimmer.common.geometry import Vec2, Vec3
from glimmer.dogfood.app import calibration as calpkg
from glimmer.dogfood.app import managed_images
from glimmer.dogfood.app.preflight import measurement
from glimmer.dogfood.common import store as storepkg

from .machine import IMachine
from .model import Check, State


class RO(Protocol):
    check: Final[storepkg.singleton.IReader[Check]]


class RW(Protocol):
    check: Final[storepkg.singleton.IWriter[Check]]
    images: Final[managed_images.IWriter]


class IDatastore(storepkg.IDatastore[RO, RW], Protocol):
    pass


@dataclass(kw_only=True, slots=True)
class Service:
    datastore: Final[IDatastore]
    machine: Final[IMachine]
    calibration: Final[calpkg.Service]
    on_changed: Final[Emitter[Check]]
    on_done: Final[Emitter[Check]]

    def get(self) -> Check:
        with self.datastore.ro() as ds:
            return ds.check.get()

    @contextmanager
    def _mut(self) -> Generator[tuple[Check, RW, Callable[[], None]]]:
        with self.datastore.rw() as ds:
            check = ds.check.get()

            def notify():
                ds.check.save(check)
                self.on_changed.emit(check)

            yield check, ds, notify

            notify()

    def start(self) -> Check:
        with self._mut() as (check, _, _):
            cal = self.calibration.get()
            check.start(
                position=cal.bottom_camera_position,
                pixels_per_mm=cal.bottom_camera_pixels_per_mm,
            )
            return check

    def move_to_initial(self) -> Check:
        with self._mut() as (check, _, notify):
            start_position = check.start_moving_to_initial()
            notify()

            self.machine.move_bottom_camera_nozzle(start_position)

            check.finish_moving_to_initial()
            return check

    def measure_position(self) -> Check:
        with self._mut() as (check, ds, notify):
            if check.state == State.STARTED:
                self.move_to_initial()

            start_position = check.start_measuring_position()
            notify()

            result = self.machine.measure_bottom_camera_position(
                starting_position=start_position.xy,
                options=check.options,
            )

            result = measurement.save_result_image(
                ds.images,
                result,
            )

            _, position = check.finish_measuring_position(result)
            notify()

            self.machine.move_bottom_camera_nozzle(position)

            return check

    def adjust_position(self, position: Vec2 | Vec3) -> Check:
        with self._mut() as (check, _, _):
            position = check.adjust_position(position)
            self.machine.move_bottom_camera_nozzle(position)
            return check

    def adjust_options(self, options: measurement.NozzleOptions) -> Check:
        with self._mut() as (check, _, _):
            check.adjust_options(options=options)
            return check

    def confirm_measured_position(self) -> Check:
        with self._mut() as (check, _, _):
            confirmed_position = check.confirm_measured_position()
            self._save_position(confirmed_position)
            return check

    def confirm_manual_position(self) -> Check:
        with self._mut() as (check, _, _):
            confirmed_position = check.confirm_manual_position()
            self._save_position(confirmed_position)
            return check

    def _save_position(self, position: Vec3):
        self.machine.confirm_bottom_camera_position(position)

        cal = self.calibration.get()
        cal.bottom_camera_position = position
        self.calibration.save(cal)

    def measure_pixels_per_mm(self) -> Check:
        with self._mut() as (check, ds, notify):
            check.start_measuring_pixels_per_mm()
            notify()

            result = self.machine.measure_bottom_camera_pixels_per_mm(
                starting_position=check.position.xy,
                options=check.options,
            )

            result = measurement.save_result_image(
                ds.images,
                result,
            )

            check.finish_measuring_pixels_per_mm(result)
            notify()

            # Move back to the central position after measuring.
            self.machine.move_bottom_camera_nozzle(check.position)

            return check

    def confirm_measured_pixels_per_mm(self) -> Check:
        with self._mut() as (check, _, _):
            pixels_per_mm = check.confirm_measured_pixels_per_mm()
            self._save_pixels_per_mm(pixels_per_mm)

        self.on_done.emit(check)
        return check

    def confirm_manual_pixels_per_mm(self) -> Check:
        with self._mut() as (check, _, _):
            pixels_per_mm = check.confirm_manual_pixels_per_mm()
            self._save_pixels_per_mm(pixels_per_mm)

        self.on_done.emit(check)
        return check

    def _save_pixels_per_mm(self, pixels_per_mm: float):
        self.machine.confirm_bottom_camera_pixels_per_mm(pixels_per_mm)

        # TODO: Should this hold a rw lock while doing get-modify-save?
        cal = self.calibration.get()
        cal.bottom_camera_pixels_per_mm = pixels_per_mm
        self.calibration.save(cal)

    def skip(self) -> Check:
        with self._mut() as (check, _, _):
            check.skip()

        self.on_done.emit(check)
        return check
