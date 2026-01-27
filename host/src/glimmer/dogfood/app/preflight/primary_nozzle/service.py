# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec3
from glimmer.dogfood.app.preflight import check

from .machine import IMachine
from .model import Check

type Repository = check.IRepository[Check]
type ExclusiveContext = check.ExclusiveContext[Check]


@dataclass(kw_only=True, slots=True)
class Service:
    check: Final[Repository]
    machine: Final[IMachine]
    on_done: Final[Callable[[], None]] | None = None

    def get(self) -> Check | None:
        return self.check.optional()

    def start(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            machine = self.machine

            name = machine.get_primary_nozzle_name()
            reference = machine.get_primary_nozzle_reference_position()
            offset = machine.get_primary_nozzle_offset()

            check.start(
                name=name,
                reference_position=reference,
                initial_offset=offset,
            )

            return check

    def move_to_reference(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            position = check.start_moving_to_reference()
            ctx.checkpoint()

            self.machine.clear_primary_nozzle_rotation()
            self.machine.move_primary_nozzle_uncalibrated(position)

            check.finish_moving_to_reference()

            return check

    def adjust_position(self, position: Vec3) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            check.adjust_position(position)

            self.machine.move_primary_nozzle_uncalibrated(position)

            return check

    def confirm(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            check.confirm()

            self.machine.confirm_primary_nozzle_offset(check.offset)

        if self.on_done:
            self.on_done()

        return check

    def skip(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            check.skip()

        if self.on_done:
            self.on_done()

        return check
