# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.geometry.vec3 import Vec3
from glimmer.dogfood.app.common.jogger import JoggerXYZ

from .models import CheckFeeder, State
from .provider import IProvider
from .repository import IRepository


@dataclass(kw_only=True, slots=True)
class CheckFeederService(ChangeNotifier):
    provider: IProvider
    repository: IRepository

    check_feeder: CheckFeeder = field(init=False)

    def __post_init__(self):
        self.check_feeder = self.repository.get()
        self.jogger = JoggerXYZ(
            name=f"feeder:{self.feeder.name}:xyz",
            robot=self.provider.create_feeder_pick_xyz_robot(self.feeder.nozzle),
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
    def skip(self):
        self.check_feeder.skip()
        self.repository.save(self.check_feeder)

    @notify_listeners
    def check_presence(self):
        self.check_feeder.as_checking_presence()
        self.notify_listeners()

        is_present = self.provider.check_feeder_presence(feeder=self.feeder.name)

        if is_present:
            self.check_feeder.as_present()
        else:
            self.check_feeder.as_not_present()

    @notify_listeners
    def check_pick_xyz(self):
        pick_xyz = self.check_feeder.set_default_pick_xyz(self.provider.fallback_feeder_pick_xyz())
        self.check_feeder.as_moving_to_xyz()
        self.notify_listeners()

        self.jogger.move(pick_xyz, save=True)

        self.check_feeder.as_checking_xyz()

    @notify_listeners
    def adjust_pick_xyz(self, xyz: Vec3):
        self.check_feeder.state.assert_in(State.CHECKING_PICK_XYZ)
        self.jogger.move(xyz)

    @notify_listeners
    def confirm_pick_xyz(self):
        self.check_feeder.set_pick_xyz(self.jogger.position)
        self.check_feeder.confirm()
        self.repository.save(self.check_feeder)
