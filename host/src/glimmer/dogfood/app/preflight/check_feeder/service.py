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
    check_feeder: CheckFeeder
    machine: IMachineService

    on_complete: Final[Emitter[CheckFeeder]] = field(init=False, repr=False, default_factory=Emitter)

    def __post_init__(self):
        feeder = self.check_feeder.feeder
        self.jogger = JoggerXYZ(
            name=f"feeder:{feeder.name}:xyz",
            robot=self.machine.create_feeder_pick_xyz_robot(feeder.nozzle),
        )

    @notify_listeners
    def check_presence(self):
        m = self.check_feeder

        m.start_checking_presence()
        self.notify_listeners()

        is_present = self.machine.check_feeder_presence(feeder=m.feeder.name)

        m.finish_checking_presence(is_present=is_present)

    @notify_listeners
    def check_pick_xyz(self):
        m = self.check_feeder

        pick_xyz = m.set_default_pick_xyz(self.machine.fallback_feeder_pick_xyz())

        m.start_moving_to_xyz()
        self.notify_listeners()

        self.jogger.move(pick_xyz, save=True)

        m.finish_moving_to_xyz()

    @notify_listeners
    def adjust_pick_xyz(self, xyz: Vec3):
        self.check_feeder.state.assert_in(State.CHECKING_PICK_XYZ)
        self.jogger.move(xyz)

    @notify_listeners
    def confirm_pick_xyz(self):
        m = self.check_feeder
        m.set_pick_xyz(self.jogger.position)
        m.confirm()
        self.on_complete.fire(self.check_feeder)
        self.on_complete.clear()

    @notify_listeners
    def skip(self):
        m = self.check_feeder

        m.skip()

        self.on_complete.fire(m)
        self.on_complete.clear()
