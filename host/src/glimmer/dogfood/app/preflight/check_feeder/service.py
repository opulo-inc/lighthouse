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
        self.jogger = JoggerXYZ(
            name=f"feeder:{self.feeder.name}:xyz",
            robot=self.machine.create_feeder_pick_xyz_robot(self.feeder.nozzle),
        )

    @property
    def name(self):
        return self.feeder.name

    @property
    def feeder(self):
        return self.check_feeder.feeder

    @property
    def is_optional(self) -> bool:
        return self.check_feeder.is_optional

    @notify_listeners
    def check_presence(self):
        self.check_feeder.start_checking_presence()
        self.notify_listeners()

        is_present = self.machine.check_feeder_presence(feeder=self.feeder.name)

        self.check_feeder.finish_checking_presence(is_present=is_present)

    @notify_listeners
    def check_pick_xyz(self):
        pick_xyz = self.check_feeder.set_default_pick_xyz(self.machine.fallback_feeder_pick_xyz())
        self.check_feeder.start_moving_to_xyz()
        self.notify_listeners()

        self.jogger.move(pick_xyz, save=True)

        self.check_feeder.finish_moving_to_xyz()

    @notify_listeners
    def adjust_pick_xyz(self, xyz: Vec3):
        self.check_feeder.state.assert_in(State.CHECKING_PICK_XYZ)
        self.jogger.move(xyz)

    @notify_listeners
    def confirm_pick_xyz(self):
        self.check_feeder.set_pick_xyz(self.jogger.position)
        self.check_feeder.confirm()
        self.on_complete.fire(self.check_feeder)
        self.on_complete.clear()

    @notify_listeners
    def skip(self):
        self.check_feeder.skip()
        self.on_complete.fire(self.check_feeder)
        self.on_complete.clear()
