# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.events import Event
from glimmer.common.geometry import Vec2, Vec3
from glimmer.dogfood.app import calibration as calpkg
from glimmer.dogfood.app import managed_images
from glimmer.dogfood.app.calibration import Calibration
from glimmer.dogfood.app.preflight import measurement
from glimmer.dogfood.common import store as storepkg

from .machine import IMachine
from .model import Check, State


class IDatastore(Protocol):
    class RO(Protocol):
        check: Final[storepkg.singleton.IReader[Check]]
        calibration: Final[calpkg.IReader]

    class RW(Protocol):
        check: Final[storepkg.singleton.IWriter[Check]]
        calibration: Final[calpkg.IWriter]
        images: Final[managed_images.IWriter]

    @contextmanager
    def ro(self) -> Generator[RO]: ...

    @contextmanager
    def rw(self) -> Generator[RW]: ...


@dataclass(kw_only=True, slots=True, frozen=True)
class SavedEvent:
    check: Check


@dataclass(kw_only=True, slots=True)
class Service:
    datastore: Final[IDatastore]
    machine: Final[IMachine]
    on_saved: Final[Event[SavedEvent]] = field(default_factory=Event)
    on_done: Final[Callable[[], None]] | None = None

    def get(self) -> Check:
        with self.datastore.ro() as ds:
            return ds.check.get()

    @contextmanager
    def _mut(self) -> Generator[tuple[Check, Calibration, IDatastore.RW, Callable[[], None]]]:
        with self.datastore.rw() as ds:
            check = ds.check.get()
            cal = ds.calibration.get()
            assert cal is not None

            def notify():
                ds.check.save(check)
                ds.calibration.save(cal)
                self.on_saved.emit(SavedEvent(check=check))

            yield check, cal, ds, notify

            notify()

    def start(self) -> Check:
        with self._mut() as (check, cal, _, _):
            check.start(
                position=cal.bottom_camera_position,
                pixels_per_mm=cal.bottom_camera_pixels_per_mm,
            )
            return check

    def move_to_initial(self) -> Check:
        with self._mut() as (check, _, _, notify):
            start_position = check.start_moving_to_initial()
            notify()

            self.machine.move_bottom_camera_nozzle(start_position)

            check.finish_moving_to_initial()
            return check

    def measure_position(self) -> Check:
        with self._mut() as (check, _, ds, notify):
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
        with self._mut() as (check, _, _, _):
            position = check.adjust_position(position)
            self.machine.move_bottom_camera_nozzle(position)
            return check

    def adjust_options(self, options: measurement.NozzleOptions) -> Check:
        with self._mut() as (check, _, _, _):
            check.adjust_options(options=options)
            return check

    def confirm_measured_position(self) -> Check:
        with self._mut() as (check, _, _, _):
            confirmed_position = check.confirm_measured_position()
            self._save_position(confirmed_position)
            return check

    def confirm_manual_position(self) -> Check:
        with self._mut() as (check, _, _, _):
            confirmed_position = check.confirm_manual_position()
            self._save_position(confirmed_position)
            return check

    def _save_position(self, position: Vec3):
        self.machine.confirm_bottom_camera_position(position)

        with self._mut() as (_, cal, _, _):
            cal.bottom_camera_position = position

    def measure_pixels_per_mm(self) -> Check:
        with self._mut() as (check, _, ds, notify):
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
        with self._mut() as (check, _, _, _):
            pixels_per_mm = check.confirm_measured_pixels_per_mm()
            self._save_pixels_per_mm(pixels_per_mm)

        self._notify_done()
        return check

    def confirm_manual_pixels_per_mm(self) -> Check:
        with self._mut() as (check, _, _, _):
            pixels_per_mm = check.confirm_manual_pixels_per_mm()
            self._save_pixels_per_mm(pixels_per_mm)

        self._notify_done()
        return check

    def _save_pixels_per_mm(self, pixels_per_mm: float):
        self.machine.confirm_bottom_camera_pixels_per_mm(pixels_per_mm)

        with self._mut() as (_, cal, _, _):
            cal.bottom_camera_pixels_per_mm = pixels_per_mm

    def skip(self) -> Check:
        with self._mut() as (check, _, _, _):
            check.skip()

        self._notify_done()
        return check

    def _notify_done(self):
        if self.on_done:
            self.on_done()
