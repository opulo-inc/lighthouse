# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, override

from glimmer.common.geometry.vec3 import Vec3
from glimmer.dogfood.app.common.jogger import IRobotXYZ, XYZRobotStub


class IMachineService(Protocol):
    def fallback_feeder_pick_position(self) -> Vec3: ...
    def create_feeder_pick_position_robot(self, nozzle: str) -> IRobotXYZ: ...
    def check_feeder_presence(self, feeder: str) -> bool: ...


@dataclass(kw_only=True)
class MachineServiceStub(IMachineService):
    is_feeder_present_: bool = False
    robot_: XYZRobotStub = field(init=False, default_factory=XYZRobotStub)

    @override
    def fallback_feeder_pick_position(self) -> Vec3:
        return Vec3()

    @override
    def create_feeder_pick_position_robot(self, nozzle):
        return self.robot_

    @override
    def check_feeder_presence(self, feeder):
        return self.is_feeder_present_
