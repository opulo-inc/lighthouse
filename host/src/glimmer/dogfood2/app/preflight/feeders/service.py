# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.geometry import Vec3
from glimmer.dogfood2.app.job.models import Feeder

from .machine import IMachine
from .model import Check, FeederCheck


@dataclass(kw_only=True, slots=True)
class Service(ChangeNotifier):
    machine: Final[IMachine]
    check: Final[Check] = field(default_factory=Check)

    def __post_init__(self):
        self.check.add_listener(self.notify_listeners)

    @notify_listeners
    def prepare(self, feeders: Iterable[Feeder]):
        self.check.initialize(feeders)
        self.notify_listeners()

        present_feeders = self.machine.initialize_feeders()

        self.check.finish_preparing(present_feeders=present_feeders)

    @notify_listeners
    def start_checking(self):
        self.check.start_checking_feeders()

    @property
    def current_feeder(self) -> FeederService | None:
        if not self.check.is_checking:
            return None

        feeder_ = self.check.current_feeder

        if feeder_ is None:
            return None

        service = FeederService(
            machine=self.machine,
            check=feeder_,
        )

        return service

    def confirm(self):
        self.check.confirm()

    def skip(self):
        self.check.skip()

    def cancel(self):
        self.check.cancel()


@dataclass(kw_only=True, slots=True)
class FeederService(ChangeNotifier):
    check: Final[FeederCheck]
    machine: Final[IMachine]

    def __post_init__(self):
        self.check.add_listener(self.notify_listeners)

    @notify_listeners
    def check_presence(self):
        m = self.check

        m.start_checking_presence()
        self.notify_listeners()

        is_present = self.machine.check_feeder_presence(feeder=m.feeder.name)

        m.finish_checking_presence(is_present=is_present)

    @notify_listeners
    def check_pick_position(self):
        m = self.check

        m.set_default_pick_position(self.machine.get_default_pick_position())

        nozzle, position = m.start_moving_to_pick_position()
        self.notify_listeners()

        self.machine.move_nozzle(nozzle, position)

        m.finish_moving_to_pick_position()

    @notify_listeners
    def adjust_pick_position(self, position: Vec3):
        nozzle, position = self.check.adjust_pick_position(position)
        self.machine.move_nozzle(nozzle, position)

    def confirm_pick_position(self):
        self.check.confirm()

    def skip(self):
        self.check.skip()

    def cancel(self):
        self.check.cancel()
