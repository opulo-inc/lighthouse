# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.events import Emitter
from glimmer.common.geometry import Vec3
from glimmer.dogfood.app import job as jobpkg
from glimmer.dogfood.common import store as storepkg

from .machine import IMachine
from .model import Check, FeederCheck


class RO(Protocol):
    check: Final[storepkg.singleton.IReader[Check]]


class RW(Protocol):
    check: Final[storepkg.singleton.IWriter[Check]]


class IDatastore(storepkg.IDatastore[RO, RW], Protocol):
    pass


@dataclass(kw_only=True, slots=True)
class Service:
    datastore: Final[IDatastore]
    machine: Final[IMachine]
    job: Final[jobpkg.Service]
    on_changed: Final[Emitter[Check]]
    on_done: Final[Emitter[Check]]

    current_feeder: FeederService = field(init=False)

    def __post_init__(self):
        self.current_feeder = FeederService(
            datastore=self.datastore,
            machine=self.machine,
            job=self.job,
            on_changed=self.on_changed,
        )

    def get(self) -> Check:
        with self.datastore.ro() as ds:
            return ds.check.get()

    @contextmanager
    def _mut(self) -> Generator[tuple[Check, RW, Callable[[], None]]]:
        with self.datastore.rw() as ds:
            check = ds.check.get()

            def notify():
                ds.check.save(check)
                self.on_changed.emit(check)

            yield check, ds, notify

            notify()

    def start(self) -> Check:
        with self._mut() as (check, _, notify):
            job = self.job.get()

            check.start_checking_presence()
            notify()

            present_feeders = self.machine.initialize_feeders(
                job.feeders_for_preflight,
            )

            check.finish_checking_presence(present_feeders)

            return check

    def start_checking(self) -> Check:
        with self._mut() as (check, _, _):
            check.start_checking_feeders()
            return check

    def confirm(self) -> Check:
        with self._mut() as (check, _, _):
            check.confirm()

        self.on_done.emit(check)
        return check

    def skip(self) -> Check:
        with self._mut() as (check, _, _):
            check.skip()

        self.on_done.emit(check)
        return check


@dataclass(kw_only=True, slots=True)
class FeederService:
    datastore: Final[IDatastore]
    machine: Final[IMachine]
    job: Final[jobpkg.Service]
    on_changed: Final[Emitter[Check]]

    def get(self) -> FeederCheck | None:
        with self.datastore.ro() as s:
            return s.check.get().current_feeder

    @contextmanager
    def _mut(self) -> Generator[tuple[FeederCheck, RW, Callable[[], None]]]:
        with self.datastore.rw() as ds:
            check = ds.check.get()
            current_feeder = check.expect_current_feeder

            def notify():
                ds.check.save(check)
                self.on_changed.emit(check)

            yield current_feeder, ds, notify

            notify()

    def start(self) -> FeederCheck:
        return self.check_presence()

    def check_presence(self) -> FeederCheck:
        with self._mut() as (feeder, _, notify):
            feeder.start_checking_presence()
            notify()

            result = self.machine.check_feeder_presence(feeder=feeder.feeder)

            feeder.finish_checking_presence(result)
            return feeder

    def check_pick_position(self) -> FeederCheck:
        with self._mut() as (feeder, _, notify):
            feeder.set_default_pick_position(self.machine.get_default_pick_position())

            nozzle, position = feeder.start_moving_to_pick_position()
            notify()

            self.machine.move_nozzle(nozzle, position)

            feeder.finish_moving_to_pick_position()
            return feeder

    def adjust_pick_position(self, position: Vec3) -> FeederCheck:
        with self._mut() as (feeder, _, notify):
            nozzle, position = feeder.adjust_pick_position(position)
            notify()

            self.machine.move_nozzle(nozzle, position)
            return feeder

    def confirm_pick_position(self) -> FeederCheck:
        with self._mut() as (feeder, _, notify):
            job = self.job.get()

            feeder.confirm()

            self.job.save(job)
            notify()

            self.machine.move_nozzle_to_safe_z(feeder.feeder.nozzle)

            return feeder

    def skip(self) -> FeederCheck:
        with self._mut() as (feeder, _, _):
            feeder.skip()
            return feeder
