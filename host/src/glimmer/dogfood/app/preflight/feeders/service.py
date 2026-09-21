# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.events import Emitter, Listen
from glimmer.common.geometry import Vec3
from glimmer.dogfood.app import job as jobpkg
from glimmer.dogfood.common import store

from .machine import IMachine
from .model import Check, FeederCheck

type IStore = store.singleton.IStore[Check]


class IReadOnlyFeederService(Protocol):
    def get(self) -> FeederCheck | None: ...


class IReadOnlyService(Protocol):
    on_changed: Final[Listen[Check]]
    current_feeder: Final[IReadOnlyFeederService]

    def get(self) -> Check: ...


@dataclass(kw_only=True, slots=True)
class Service:
    store: Final[IStore]
    machine: Final[IMachine]
    job: Final[jobpkg.Service]

    on_changed: Final[Emitter[Check]] = field(default_factory=Emitter)
    on_done: Final[Emitter[Check]] = field(default_factory=Emitter)

    current_feeder: FeederService = field(init=False)

    def __post_init__(self):
        self.current_feeder = FeederService(parent=self)
        self.current_feeder.on_done(self._handle_feeder_done)

    def get(self) -> Check:
        return self.store.get()

    @contextmanager
    def _mut(self) -> Generator[tuple[Check, Callable[[], None]]]:
        check = self.get()

        def notify():
            self.store.save(check)
            self.on_changed.emit(check)

        yield check, notify

        notify()

    def _handle_feeder_done(self, feeder: FeederCheck) -> None:
        with self._mut() as (check, _):
            check.handle_feeder_done(feeder)

    def start(self) -> Check:
        with self._mut() as (check, notify):
            job = self.job.get()

            check.start_checking_presence()
            notify()

            present_feeders = self.machine.initialize_feeders(
                job.feeders_for_preflight,
            )

            check.finish_checking_presence(present_feeders)

            return check

    def start_checking(self) -> Check:
        with self._mut() as (check, _):
            check.start_checking_feeders()
            return check

    def confirm(self) -> Check:
        with self._mut() as (check, _):
            check.confirm()

        self.on_done.emit(check)
        return check

    def skip(self) -> Check:
        with self._mut() as (check, _):
            check.skip()

        self.on_done.emit(check)
        return check


@dataclass(kw_only=True, slots=True)
class FeederService:
    parent: Final[Service]

    on_done: Final[Emitter[FeederCheck]] = field(default_factory=Emitter)

    def get(self) -> FeederCheck | None:
        return self.parent.get().current_feeder

    @contextmanager
    def _mut(self) -> Generator[tuple[FeederCheck, Callable[[], None]]]:
        check = self.parent.get()
        current_feeder = check.expect_current_feeder

        def notify():
            self.parent.store.save(check)
            self.parent.on_changed.emit(check)

        yield current_feeder, notify

        notify()

    def start(self) -> FeederCheck:
        return self.check_presence()

    def check_presence(self) -> FeederCheck:
        with self._mut() as (feeder, notify):
            feeder.start_checking_presence()
            notify()

            result = self.parent.machine.check_feeder_presence(feeder=feeder.feeder)

            feeder.finish_checking_presence(result)
            return feeder

    def check_pick_position(self) -> FeederCheck:
        with self._mut() as (feeder, notify):
            feeder.set_default_pick_position(self.parent.machine.get_default_pick_position())

            nozzle, position = feeder.start_moving_to_pick_position()
            notify()

            self.parent.machine.move_nozzle(nozzle, position)

            feeder.finish_moving_to_pick_position()
            return feeder

    def adjust_pick_position(self, position: Vec3) -> FeederCheck:
        with self._mut() as (feeder, notify):
            nozzle, position = feeder.adjust_pick_position(position)
            notify()

            self.parent.machine.move_nozzle(nozzle, position)
            return feeder

    def confirm_pick_position(self) -> FeederCheck:
        with self._mut() as (feeder, notify):
            job = self.parent.job.get()

            feeder.confirm()
            self.on_done.emit(feeder)

            self.parent.job.update(job)
            notify()

            self.parent.machine.move_nozzle_to_safe_z(feeder.feeder.nozzle)

            return feeder

    def skip(self) -> FeederCheck:
        with self._mut() as (feeder, _):
            feeder.skip()
            self.on_done.emit(feeder)
            return feeder
