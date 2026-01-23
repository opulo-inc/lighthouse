# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec3
from glimmer.dogfood.app import job
from glimmer.dogfood.app.preflight.check_repository import ICheckRepository

from .machine import IMachine
from .model import Check, FeederCheck

type Repository = ICheckRepository[Check]


@dataclass(kw_only=True, slots=True)
class Service:
    check: Final[Repository]
    job: Final[job.IRepository]
    machine: Final[IMachine]
    on_done: Final[Callable[[], None]] | None = None

    def start(self) -> Check:
        check = self.check.get()
        check.start_checking_presence()
        self.check.save()

        present_feeders = self.machine.initialize_feeders()

        check.finish_checking_presence(present_feeders=present_feeders)
        self.check.save()

        return check

    def start_checking(self) -> Check:
        check = self.check.get()
        check.start_checking_feeders()
        self.check.save()
        return check

    @property
    def current_feeder(self) -> FeederService | None:
        check = self.check.get()
        if not check.is_checking:
            return None

        feeder_ = check.current_feeder

        if feeder_ is None:
            return None

        service = FeederService(
            feeders=self.check,
            job=self.job,
            feeder=feeder_,
            machine=self.machine,
        )

        return service

    def confirm(self) -> Check:
        check = self.check.get()
        check.confirm()
        self.check.save()
        self._notify_done()
        return check

    def skip(self) -> Check:
        check = self.check.get()
        check.skip()
        self.check.save()
        self._notify_done()
        return check

    def _notify_done(self):
        if self.on_done is not None:
            self.on_done()


@dataclass(kw_only=True, slots=True)
class FeederService:
    feeder: Final[FeederCheck]
    feeders: Final[Repository]
    job: Final[job.IRepository]
    machine: Final[IMachine]

    def start(self):
        self.check_presence()

    def check_presence(self):
        check = self.feeder

        check.start_checking_presence()
        self.feeders.save()

        is_present = self.machine.check_feeder_presence(feeder=check.feeder.name)

        check.finish_checking_presence(is_present=is_present)

    def check_pick_position(self):
        check = self.feeder

        check.set_default_pick_position(self.machine.get_default_pick_position())

        nozzle, position = check.start_moving_to_pick_position()
        self.feeders.save()

        self.machine.move_nozzle(nozzle, position)

        check.finish_moving_to_pick_position()

    def adjust_pick_position(self, position: Vec3):
        nozzle, position = self.feeder.adjust_pick_position(position)
        self.machine.move_nozzle(nozzle, position)
        self.feeders.save()

    def confirm_pick_position(self):
        self.feeder.confirm()
        self.feeders.save()
        self.job.save()
        return self.feeder

    def skip(self):
        self.feeder.skip()
        self.feeders.save()
        return self.feeder
