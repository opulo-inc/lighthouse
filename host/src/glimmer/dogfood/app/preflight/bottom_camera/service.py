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

type Repository = check.IRepository[Check]
type ExclusiveContext = check.ExclusiveContext[Check]


@dataclass(kw_only=True, slots=True)
class Service:
    check: Final[Repository]
    machine: Final[IMachine]
    image_saver: Final[ImageSaver | None] = None
    on_done: Final[Callable[[], None]] | None = None

    def get(self) -> Check | None:
        return self.check.optional()

    def start(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            machine = self.machine

            position = machine.get_bottom_camera_position()
            pixels_per_mm = machine.get_bottom_camera_pixels_per_mm()

            check.start(
                position=position,
                pixels_per_mm=pixels_per_mm,
            )

            return check

    def move_to_initial(self) -> Check:
        with self.check.exclusive() as ctx:
            return self._move_to_initial_locked(ctx)

    def _move_to_initial_locked(self, ctx: ExclusiveContext) -> Check:
        check = ctx.check

        start_position = check.start_moving_to_initial()
        ctx.checkpoint()

        self.machine.move_bottom_camera_nozzle(start_position)

        check.finish_moving_to_initial()

        return check

    def measure_position(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            if check.state == State.STARTED:
                check = self._move_to_initial_locked(ctx)
                ctx.checkpoint()

            start_position = check.start_measuring_position()
            ctx.checkpoint()

            result = self.machine.measure_bottom_camera_position(
                starting_position=start_position.xy,
                options=check.options,
            )

            if self.image_saver:
                result = measurement.save_result_image(self.image_saver, result)

            _, position = check.finish_measuring_position(result)
            ctx.checkpoint()

            self.machine.move_bottom_camera_nozzle(position)

            return check

    def adjust_position(self, position: Vec2 | Vec3) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            position = check.adjust_position(position)

            self.machine.move_bottom_camera_nozzle(position)

            return check

    def adjust_options(self, options: measurement.NozzleOptions) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            check.adjust_options(options=options)

            return check

    def confirm_measured_position(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            confirmed_position = check.confirm_measured_position()
            self.machine.confirm_bottom_camera_position(confirmed_position)

            return check

    def confirm_manual_position(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            confirmed_position = check.confirm_manual_position()

            self.machine.confirm_bottom_camera_position(confirmed_position)

            return check

    def measure_pixels_per_mm(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            check.start_measuring_pixels_per_mm()
            ctx.checkpoint()

            result = self.machine.measure_bottom_camera_pixels_per_mm(
                starting_position=check.position.xy,
                options=check.options,
            )

            if self.image_saver:
                result = measurement.save_result_image(self.image_saver, result)

            check.finish_measuring_pixels_per_mm(result)
            ctx.checkpoint()

            # Move back to the central position after measuring.
            self.machine.move_bottom_camera_nozzle(check.position)

            return check

    def confirm_measured_pixels_per_mm(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            pixels_per_mm = check.confirm_measured_pixels_per_mm()

            self.machine.confirm_bottom_camera_pixels_per_mm(pixels_per_mm)

        self._notify_done()
        return check

    def confirm_manual_pixels_per_mm(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            pixels_per_mm = check.confirm_manual_pixels_per_mm()

            self.machine.confirm_bottom_camera_pixels_per_mm(pixels_per_mm)

        self._notify_done()
        return check

    def skip(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check
            check.skip()

        self._notify_done()
        return check

    def _notify_done(self):
        if self.on_done:
            self.on_done()
