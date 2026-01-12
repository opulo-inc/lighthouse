# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec3
from glimmer.dogfood2.app import job
from glimmer.dogfood2.app.preflight.check_repository import ICheckRepository

from .machine import IMachine
from .model import Check, FeederCheck


@dataclass(kw_only=True, slots=True)
class Service:
    repository: Final[ICheckRepository[Check]]
    job: Final[job.IRepository]
    machine: Final[IMachine]
    on_done: Final[Callable[[], None]] | None = None

    def start(self):
        check = self.repository.get()
        check.start_checking_presence()
        self.repository.save()

        present_feeders = self.machine.initialize_feeders()

        check.finish_checking_presence(present_feeders=present_feeders)
        self.repository.save()

    def start_checking(self):
        check = self.repository.get()
        check.start_checking_feeders()
        self.repository.save()

    @property
    def current_feeder(self) -> FeederService | None:
        check = self.repository.get()
        if not check.is_checking:
            return None

        feeder_ = check.current_feeder

        if feeder_ is None:
            return None

        service = FeederService(
            repository=self.repository,
            job=self.job,
            feeder=feeder_,
            machine=self.machine,
        )

        return service

    def confirm(self):
        check = self.repository.get()
        check.confirm()
        self.repository.save()
        self._notify_done()

    def skip(self):
        check = self.repository.get()
        check.skip()
        self.repository.save()
        self._notify_done()

    def _notify_done(self):
        if self.on_done is not None:
            self.on_done()


@dataclass(kw_only=True, slots=True)
class FeederService:
    repository: Final[ICheckRepository[Check]]
    job: Final[job.IRepository]
    feeder: Final[FeederCheck]
    machine: Final[IMachine]

    def start(self):
        self.check_presence()

    def check_presence(self):
        check = self.feeder

        check.start_checking_presence()
        self.repository.save()

        is_present = self.machine.check_feeder_presence(feeder=check.feeder.name)

        check.finish_checking_presence(is_present=is_present)

    def check_pick_position(self):
        check = self.feeder

        check.set_default_pick_position(self.machine.get_default_pick_position())

        nozzle, position = check.start_moving_to_pick_position()
        self.repository.save()

        self.machine.move_nozzle(nozzle, position)

        check.finish_moving_to_pick_position()

    def adjust_pick_position(self, position: Vec3):
        nozzle, position = self.feeder.adjust_pick_position(position)
        self.machine.move_nozzle(nozzle, position)
        self.repository.save()

    def confirm_pick_position(self):
        self.feeder.confirm()
        self.repository.save()
        self.job.save()

    def skip(self):
        self.feeder.skip()
        self.repository.save()
