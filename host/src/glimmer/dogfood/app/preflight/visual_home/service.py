# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec2
from glimmer.dogfood.app.managed_images import ImageSaver
from glimmer.dogfood.app.preflight import check, measurement

from .machine import IMachine
from .model import Check, State

type Repository = check.IRepository[Check]
type ExclusiveContext = check.ExclusiveContext[Check]


@dataclass(kw_only=True, slots=True, repr=False)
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

            rough_position = self.machine.get_visual_home_position()
            was_previously_homed = self.machine.is_visually_homed()

            check.start(
                rough_position=rough_position,
                was_previously_homed=was_previously_homed,
            )

            return check

    def move_to_initial(self) -> Check:
        with self.check.exclusive() as ctx:
            return self._move_to_initial_locked(ctx)

    def _move_to_initial_locked(self, ctx: ExclusiveContext):
        check = ctx.check

        initial_position = check.start_moving_to_initial()
        ctx.checkpoint()

        self.machine.move_head_uncalibrated(initial_position)

        check.finish_moving_to_initial()

        return check

    def measure(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            if check.state == State.STARTED:
                check = self._move_to_initial_locked(ctx)
                ctx.checkpoint()

            position = check.start_measuring()
            ctx.checkpoint()

            result = self.machine.measure_visual_home_position(
                starting_position=position,
                options=check.options,
            )

            if self.image_saver:
                result = measurement.save_result_image(self.image_saver, result)

            _, position = check.finish_measuring(result)

            ctx.checkpoint()

            # move back to the starting position if needed
            self.machine.move_head_uncalibrated(position)

            return check

    def adjust_position(self, position: Vec2) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            check.adjust_position(position)

            self.machine.move_head_uncalibrated(position)

            return check

    def adjust_options(self, options: measurement.FiducialOptions) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            check.adjust_options(options=options)

            return check

    def confirm_measured(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            confirmed_position = check.confirm_measured()

            self.machine.confirm_visual_home_position(confirmed_position)

        self._notify_done()
        return check

    def confirm_manual(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            confirmed_position = check.confirm_manual()

            self.machine.confirm_visual_home_position(confirmed_position)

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
