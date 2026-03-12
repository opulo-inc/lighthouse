# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.geometry import Vec3
from glimmer.dogfood.app.preflight import check

from .machine import IMachine
from .model import Check, FeederCheck

type Store = check.IStore[Check]
type Session = check.ISession[Check]


@dataclass(kw_only=True, slots=True)
class Service:
    store: Final[Store]
    machine: Final[IMachine]
    on_done: Final[Callable[[], None]] | None = None

    current_feeder: FeederService = field(init=False)

    def __post_init__(self):
        self.current_feeder = FeederService(
            store=self.store,
            machine=self.machine,
        )

    def get(self) -> Check:
        return self.store.check()

    def start(self) -> Check:
        with self.store.session() as session:
            check = session.check

            check.start_checking_presence()
            session.save_check()

            present_feeders = self.machine.initialize_feeders(
                session.job.feeders_for_preflight,
            )

            check.finish_checking_presence(present_feeders)
            session.save_check()

            return check

    def start_checking(self) -> Check:
        with self.store.session() as session:
            check = session.check

            check.start_checking_feeders()
            session.save_check()

            return check

    def confirm(self) -> Check:
        with self.store.session() as session:
            check = session.check
            check.confirm()
            session.save_check()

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
        if self.on_done is not None:
            self.on_done()


@dataclass(kw_only=True, slots=True)
class FeederService:
    store: Final[Store]
    machine: Final[IMachine]

    def get(self) -> FeederCheck | None:
        return self.store.check().current_feeder

    def start(self) -> FeederCheck:
        return self.check_presence()

    def check_presence(self) -> FeederCheck:
        with self.store.session() as session:
            feeder = session.check.expect_current_feeder

            feeder.start_checking_presence()
            session.save_check()

            result = self.machine.check_feeder_presence(feeder=feeder.feeder)

            feeder.finish_checking_presence(result)
            session.save_check()

            return feeder

    def check_pick_position(self) -> FeederCheck:
        with self.store.session() as session:
            feeder = session.check.expect_current_feeder

            feeder.set_default_pick_position(self.machine.get_default_pick_position())

            nozzle, position = feeder.start_moving_to_pick_position()

            session.save_check()

            self.machine.move_nozzle(nozzle, position)

            feeder.finish_moving_to_pick_position()
            session.save_check()

            return feeder

    def adjust_pick_position(self, position: Vec3) -> FeederCheck:
        with self.store.session() as session:
            feeder = session.check.expect_current_feeder

            nozzle, position = feeder.adjust_pick_position(position)
            session.save_check()

            self.machine.move_nozzle(nozzle, position)

            return feeder

    def confirm_pick_position(self) -> FeederCheck:
        with self.store.session() as session:
            feeder = session.check.expect_current_feeder

            feeder.confirm()

            session.save_check()
            session.save_job()

            self.machine.move_nozzle_to_safe_z(feeder.feeder.nozzle)

            return feeder

    def skip(self) -> FeederCheck:
        with self.store.session() as session:
            feeder = session.check.expect_current_feeder
            feeder.skip()
            session.save_check()

            return feeder
