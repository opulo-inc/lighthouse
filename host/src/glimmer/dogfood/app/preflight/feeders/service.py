# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.geometry import Vec3
from glimmer.dogfood.app import job
from glimmer.dogfood.app.preflight import check

from .machine import IMachine
from .model import Check, FeederCheck

type Repository = check.IRepository[Check]


@dataclass(kw_only=True, slots=True)
class Service:
    check: Final[Repository]
    job: Final[job.IRepository]
    machine: Final[IMachine]
    on_done: Final[Callable[[], None]] | None = None

    current_feeder: FeederService = field(init=False)

    def __post_init__(self):
        self.current_feeder = FeederService(
            check=self.check,
            job=self.job,
            machine=self.machine,
        )

    def get(self) -> Check | None:
        return self.check.optional()

    def start(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            check.start_checking_presence()
            ctx.checkpoint()

            present_feeders = self.machine.initialize_feeders()

            check.finish_checking_presence(present_feeders=present_feeders)

            return check

    def start_checking(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            check.start_checking_feeders()

            return check

    def confirm(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check
            check.confirm()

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


@dataclass(kw_only=True, slots=True)
class FeederService:
    check: Final[Repository]
    job: Final[job.IRepository]
    machine: Final[IMachine]

    def get(self) -> FeederCheck | None:
        if (check := self.check.optional()) is None:
            return None
        return check.current_feeder

    def start(self) -> FeederCheck:
        return self.check_presence()

    def check_presence(self) -> FeederCheck:
        with self.check.exclusive() as ctx:
            feeder = ctx.check.expect_current_feeder

            feeder.start_checking_presence()
            ctx.checkpoint()

            is_present = self.machine.check_feeder_presence(feeder=feeder.feeder.name)

            feeder.finish_checking_presence(is_present=is_present)

            return feeder

    def check_pick_position(self) -> FeederCheck:
        with self.check.exclusive() as ctx:
            feeder = ctx.check.expect_current_feeder

            feeder.set_default_pick_position(self.machine.get_default_pick_position())

            nozzle, position = feeder.start_moving_to_pick_position()
            ctx.checkpoint()

            self.machine.move_nozzle(nozzle, position)

            feeder.finish_moving_to_pick_position()

            return feeder

    def adjust_pick_position(self, position: Vec3) -> FeederCheck:
        with self.check.exclusive() as ctx:
            feeder = ctx.check.expect_current_feeder

            nozzle, position = feeder.adjust_pick_position(position)

            self.machine.move_nozzle(nozzle, position)

            return feeder

    def confirm_pick_position(self) -> FeederCheck:
        with self.check.exclusive() as ctx:
            feeder = ctx.check.expect_current_feeder

            feeder.confirm()
            self.job.save()

            return feeder

    def skip(self) -> FeederCheck:
        with self.check.exclusive() as ctx:
            feeder = ctx.check.expect_current_feeder
            feeder.skip()

            return feeder
