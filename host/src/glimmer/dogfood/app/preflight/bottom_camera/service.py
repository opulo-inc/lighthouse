# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec2, Vec3
from glimmer.dogfood.app.managed_images import ImageSaver
from glimmer.dogfood.app.preflight import check, measurement

from .machine import IMachine
from .model import Check, State

type Store = check.IStore[Check]
type Session = check.ISession[Check]


@dataclass(kw_only=True, slots=True)
class Service:
    store: Final[Store]
    machine: Final[IMachine]
    image_saver: Final[ImageSaver | None] = None
    on_done: Final[Callable[[], None]] | None = None

    def get(self) -> Check:
        return self.store.check()

    def start(self) -> Check:
        with self.store.session() as session:
            check = session.check

            machine = self.machine

            position = machine.get_bottom_camera_position()
            pixels_per_mm = machine.get_bottom_camera_pixels_per_mm()

            check.start(
                position=position,
                pixels_per_mm=pixels_per_mm,
            )
            session.save_check()

            return check

    def move_to_initial(self) -> Check:
        with self.store.session() as session:
            return self._move_to_initial_locked(session)

    def _move_to_initial_locked(self, session: Session) -> Check:
        check = session.check

        start_position = check.start_moving_to_initial()
        session.save_check()

        self.machine.move_bottom_camera_nozzle(start_position)

        check.finish_moving_to_initial()
        session.save_check()

        return check

    def measure_position(self) -> Check:
        with self.store.session() as session:
            check = session.check

            if check.state == State.STARTED:
                check = self._move_to_initial_locked(session)
                session.save_check()

            start_position = check.start_measuring_position()
            session.save_check()

            result = self.machine.measure_bottom_camera_position(
                starting_position=start_position.xy,
                options=check.options,
            )

            if self.image_saver:
                result = measurement.save_result_image(self.image_saver, result)

            _, position = check.finish_measuring_position(result)
            session.save_check()

            self.machine.move_bottom_camera_nozzle(position)

            return check

    def adjust_position(self, position: Vec2 | Vec3) -> Check:
        with self.store.session() as session:
            check = session.check

            position = check.adjust_position(position)

            self.machine.move_bottom_camera_nozzle(position)
            session.save_check()

            return check

    def adjust_options(self, options: measurement.NozzleOptions) -> Check:
        with self.store.session() as session:
            check = session.check

            check.adjust_options(options=options)
            session.save_check()

            return check

    def confirm_measured_position(self) -> Check:
        with self.store.session() as session:
            check = session.check

            confirmed_position = check.confirm_measured_position()
            session.save_check()

            self.machine.confirm_bottom_camera_position(confirmed_position)

            return check

    def confirm_manual_position(self) -> Check:
        with self.store.session() as session:
            check = session.check

            confirmed_position = check.confirm_manual_position()
            session.save_check()

            self.machine.confirm_bottom_camera_position(confirmed_position)

            return check

    def measure_pixels_per_mm(self) -> Check:
        with self.store.session() as session:
            check = session.check

            check.start_measuring_pixels_per_mm()
            session.save_check()

            result = self.machine.measure_bottom_camera_pixels_per_mm(
                starting_position=check.position.xy,
                options=check.options,
            )

            if self.image_saver:
                result = measurement.save_result_image(self.image_saver, result)

            check.finish_measuring_pixels_per_mm(result)
            session.save_check()

            # Move back to the central position after measuring.
            self.machine.move_bottom_camera_nozzle(check.position)

            return check

    def confirm_measured_pixels_per_mm(self) -> Check:
        with self.store.session() as session:
            check = session.check

            pixels_per_mm = check.confirm_measured_pixels_per_mm()
            session.save_check()

            self.machine.confirm_bottom_camera_pixels_per_mm(pixels_per_mm)

        self._notify_done()
        return check

    def confirm_manual_pixels_per_mm(self) -> Check:
        with self.store.session() as session:
            check = session.check

            pixels_per_mm = check.confirm_manual_pixels_per_mm()
            session.save_check()

            self.machine.confirm_bottom_camera_pixels_per_mm(pixels_per_mm)

        self._notify_done()
        return check

    def skip(self) -> Check:
        with self.store.session() as session:
            check = session.check
            check.skip()
            session.save_check()

        self._notify_done()
        return check

    def _notify_done(self):
        if self.on_done:
            self.on_done()
