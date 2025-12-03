# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.events import Emitter
from glimmer.common.geometry import Vec3
from glimmer.dogfood.app.common.jogger import JoggerXYZ

from .machine_service import IMachineService
from .model import CheckFeeder, State


@dataclass(kw_only=True, slots=True)
class CheckFeederService(ChangeNotifier):
    check: CheckFeeder
    machine: IMachineService

    on_complete: Final[Emitter[CheckFeeder]] = field(init=False, repr=False, default_factory=Emitter)

    def __post_init__(self):
        feeder = self.check.feeder
        self.jogger = JoggerXYZ(
            name=f"feeder:{feeder.name}:xyz",
            robot=self.machine.create_feeder_pick_position_robot(feeder.nozzle),
        )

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

        position = m.set_default_pick_position(self.machine.fallback_feeder_pick_position())

        m.start_moving_to_pick_position()
        self.notify_listeners()

        self.jogger.move(position, save=True)

        m.finish_moving_to_pick_position()

    @notify_listeners
    def adjust_pick_position(self, position: Vec3):
        self.check.state.assert_in(State.CHECKING_PICK_POSITION)
        self.jogger.move(position)

    @notify_listeners
    def confirm_pick_position(self):
        m = self.check
        m.set_pick_position(self.jogger.position)
        m.confirm()
        self.on_complete.fire(self.check)
        self.on_complete.clear()

    @notify_listeners
    def skip(self):
        m = self.check

        m.skip()

        self.on_complete.fire(m)
        self.on_complete.clear()
