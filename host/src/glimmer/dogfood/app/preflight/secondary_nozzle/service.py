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

            name = machine.get_secondary_nozzle_name()
            reference = machine.get_secondary_nozzle_reference_position()
            offset = machine.get_secondary_nozzle_offset()

            check.start(
                name=name,
                reference_position=reference,
                initial_offset=offset,
            )

            return check

    def move_to_reference(self) -> Check:
        with self.check.exclusive() as ctx:
            return self._move_to_reference_locked(ctx)

    def _move_to_reference_locked(self, ctx: ExclusiveContext):
        check = ctx.check

        reference_position = check.start_moving_to_reference()
        ctx.checkpoint()

        self.machine.clear_secondary_nozzle_rotation()
        self.machine.move_secondary_nozzle_uncalibrated(reference_position)

        check.finish_moving_to_reference()

        return check

    def measure(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            if check.state == State.STARTED:
                check = self._move_to_reference_locked(ctx)

            position = check.start_measuring()
            ctx.checkpoint()

            result = self.machine.measure_secondary_nozzle_position(
                starting_position=position,
                options=check.options,
            )

            if self.image_saver:
                result = measurement.save_result_image(self.image_saver, result)

            _, position = check.finish_measuring(result)

            ctx.checkpoint()

            # move back to the starting position if needed
            self.machine.move_secondary_nozzle_uncalibrated(position)

        return check

    def adjust_position(self, position: Vec2 | Vec3) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            position = check.adjust_position(position)

            self.machine.move_secondary_nozzle_uncalibrated(position)

            return check

    def adjust_options(self, options: measurement.NozzleOptions) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            check.adjust_options(options=options)

            ctx.checkpoint()

            return check

    def confirm_measured(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            confirmed_offset = check.confirm_measured()

            self.machine.confirm_secondary_nozzle_offset(confirmed_offset)

        self._notify_done()
        return check

    def confirm_manual(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            confirmed_offset = check.confirm_manual()

            self.machine.confirm_secondary_nozzle_offset(confirmed_offset)

        self._notify_done()
        return check

    def skip(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check
            check.skip()

        self._notify_done()
        return check

    def _notify_done(self):
        if self.on_done is not None:
            self.on_done()
