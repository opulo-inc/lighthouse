# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.events import Emitter, Listen
from glimmer.common.geometry import Vec2, Vec3
from glimmer.dogfood.app import managed_images
from glimmer.dogfood.app import settings as settingspkg
from glimmer.dogfood.app.checks import measurement
from glimmer.dogfood.common import store

from .machine import IMachine
from .model import Check, State

type IStore = store.singleton.IStore[Check]


class IReadOnlyService(Protocol):
    on_changed: Final[Listen[Check]]

    def get(self) -> Check: ...


@dataclass(kw_only=True, slots=True)
class Service:
    store: Final[IStore]
    machine: Final[IMachine]
    settings: Final[settingspkg.Service]
    images: Final[managed_images.IWriter]

    on_changed: Final[Emitter[Check]] = field(default_factory=Emitter)
    on_done: Final[Emitter[Check]] = field(default_factory=Emitter)

    def get(self) -> Check:
        return self.store.get()

    @contextmanager
    def _mut(self) -> Generator[tuple[Check, Callable[[], None]]]:
        check = self.get()

        def notify():
            self.store.save(check)
            self.on_changed.emit(check)

        yield check, notify

        notify()

    def start(self) -> Check:
        with self._mut() as (check, _):
            settings = self.settings.simplified()
            check.start(
                position=Vec3(settings.bottom_camera_position, settings.bottom_camera_focal_z),
                pixels_per_mm=settings.bottom_camera_pixels_per_mm,
            )
            return check

    def move_to_initial(self) -> Check:
        with self._mut() as (check, notify):
            start_position = check.start_moving_to_initial()
            notify()

            self.machine.move_bottom_camera_nozzle(start_position)

            check.finish_moving_to_initial()
            return check

    def measure_position(self) -> Check:
        with self._mut() as (check, notify):
            if check.state == State.STARTED:
                self.move_to_initial()

            start_position = check.start_measuring_position()
            notify()

            result = self.machine.measure_bottom_camera_position(
                starting_position=start_position.xy,
                options=check.options,
            )

            result = measurement.save_result_image(
                self.images,
                result,
            )

            _, position = check.finish_measuring_position(result)
            notify()

            self.machine.move_bottom_camera_nozzle(position)

            return check

    def adjust_position(self, position: Vec2 | Vec3) -> Check:
        with self._mut() as (check, _):
            position = check.adjust_position(position)
            self.machine.move_bottom_camera_nozzle(position)
            return check

    def adjust_options(self, options: measurement.NozzleOptions) -> Check:
        with self._mut() as (check, _):
            check.adjust_options(options=options)
            return check

    def confirm_measured_position(self) -> Check:
        with self._mut() as (check, _):
            confirmed_position = check.confirm_measured_position()
            self._save_position(confirmed_position)
            return check

    def confirm_manual_position(self) -> Check:
        with self._mut() as (check, _):
            confirmed_position = check.confirm_manual_position()
            self._save_position(confirmed_position)
            return check

    def _save_position(self, position: Vec3):
        self.machine.confirm_bottom_camera_position(position)

        settings = self.settings.simplified()
        settings.bottom_camera_position = position.xy
        settings.bottom_camera_focal_z = position.z
        self.settings.save(settings)

    def measure_pixels_per_mm(self) -> Check:
        with self._mut() as (check, notify):
            check.start_measuring_pixels_per_mm()
            notify()

            result = self.machine.measure_bottom_camera_pixels_per_mm(
                starting_position=check.position.xy,
                options=check.options,
            )

            result = measurement.save_result_image(
                self.images,
                result,
            )

            check.finish_measuring_pixels_per_mm(result)
            notify()

            # Move back to the central position after measuring.
            self.machine.move_bottom_camera_nozzle(check.position)

            return check

    def confirm_measured_pixels_per_mm(self) -> Check:
        with self._mut() as (check, _):
            pixels_per_mm = check.confirm_measured_pixels_per_mm()
            self._save_pixels_per_mm(pixels_per_mm)

        self.on_done.emit(check)
        return check

    def confirm_manual_pixels_per_mm(self) -> Check:
        with self._mut() as (check, _):
            pixels_per_mm = check.confirm_manual_pixels_per_mm()
            self._save_pixels_per_mm(pixels_per_mm)

        self.on_done.emit(check)
        return check

    def _save_pixels_per_mm(self, pixels_per_mm: float):
        self.machine.confirm_bottom_camera_pixels_per_mm(pixels_per_mm)

        settings = self.settings.simplified()
        settings.bottom_camera_pixels_per_mm = pixels_per_mm
        self.settings.save(settings)

    def skip(self) -> Check:
        with self._mut() as (check, _):
            check.skip()

        self.on_done.emit(check)
        return check
