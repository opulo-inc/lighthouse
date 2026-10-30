# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.events import Emitter, Listen
from glimmer.common.geometry import Vec3
from glimmer.dogfood.app import feeders
from glimmer.dogfood.app.feeders.photon import ConfigUpdates

from .machine import IMachine
from .model import Check, FeederCheck


class IReadOnlyFeederService(Protocol):
    def get(self) -> FeederCheck | None: ...


class IReadOnlyService(Protocol):
    on_changed: Final[Listen[Check]]
    current_feeder: Final[IReadOnlyFeederService]

    def get(self) -> Check: ...


@dataclass(kw_only=True, slots=True)
class Service:
    machine: Final[IMachine]
    feeders_svc: Final[feeders.Service]

    on_changed: Final[Emitter[Check]] = field(default_factory=Emitter)
    on_done: Final[Emitter[Check]] = field(default_factory=Emitter)

    current_feeder: FeederService = field(init=False)

    _check: Check = field(default_factory=Check, init=False)

    def __post_init__(self):
        self.current_feeder = FeederService(parent=self)
        self.current_feeder.on_done(self._handle_feeder_done)

    def get(self) -> Check:
        return self._check

    @contextmanager
    def _mut(self) -> Generator[Check]:
        yield self._check
        self.notify()

    def notify(self):
        self.on_changed.emit(self._check)

    def _handle_feeder_done(self, feeder: FeederCheck) -> None:
        with self._mut() as check:
            check.handle_feeder_done()

    def reset(self):
        feeders = [feeder for feeder in self.feeders_svc.photon.list() if feeder.is_enabled]
        self._check = Check.create(feeders)
        self.notify()

    def start(self) -> Check:
        with self._mut() as check:
            check.start()

            check.start_checking_presence()
            self.notify()

            present_feeders = self.feeders_svc.photon.check_presence_all()

            check.finish_checking_presence(present_feeders)

            return check

    def start_checking(self) -> Check:
        with self._mut() as check:
            check.start_checking_feeders()
            return check

    def confirm(self) -> Check:
        with self._mut() as check:
            check.confirm()

        self.on_done.emit(check)
        return check

    def skip(self) -> Check:
        with self._mut() as check:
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
    def _mut(self) -> Generator[FeederCheck]:
        check = self.parent.get()
        current_feeder = check.expect_current_feeder
        yield current_feeder
        self.notify()

    def notify(self):
        self.parent.notify()

    def start(self) -> FeederCheck:
        return self.check_presence()

    def check_presence(self) -> FeederCheck:
        with self._mut() as check:
            check.start_checking_presence()
            self.notify()

            result = self.parent.feeders_svc.photon.check_presence(feeder_name=check.name)

            check.finish_checking_presence(result)
            return check

    def check_pick_position(self) -> FeederCheck:
        with self._mut() as check:
            if check.feeder.position is None:
                default = self.parent.machine.get_default_pick_position()
                self.parent.feeders_svc.photon.set_config(
                    check.name,
                    ConfigUpdates(
                        position=default,
                    ),
                )

            nozzle, position = check.start_moving_to_pick_position()
            self.notify()

            self.parent.machine.move_nozzle(nozzle, position)

            check.finish_moving_to_pick_position()
            return check

    def adjust_pick_position(self, position: Vec3) -> FeederCheck:
        with self._mut() as check:
            check.assert_can_adjust_pick_position()

            self.parent.feeders_svc.photon.set_config(
                check.name,
                ConfigUpdates(
                    position=position,
                ),
            )

            self.notify()

            self.parent.machine.move_nozzle(check.feeder.nozzle, position)
            return check

    def confirm_pick_position(self) -> FeederCheck:
        with self._mut() as check:
            check.confirm()

            self.parent.feeders_svc.photon.confirm(check.name)

            self.on_done.emit(check)
            self.notify()

            self.parent.machine.move_nozzle_to_safe_z(check.feeder.nozzle)

            return check

    def skip(self) -> FeederCheck:
        with self._mut() as feeder:
            feeder.skip()
            self.on_done.emit(feeder)
            return feeder
