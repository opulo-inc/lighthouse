# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.geometry import Vec3

from .machine_service import IMachineService
from .model import CheckFeeder


@dataclass(kw_only=True, slots=True)
class CheckFeederService(ChangeNotifier):
    check: Final[CheckFeeder]
    machine: Final[IMachineService]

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

        m.set_default_pick_position(self.machine.fallback_feeder_pick_position())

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
