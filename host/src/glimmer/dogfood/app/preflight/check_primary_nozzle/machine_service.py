# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, override

from glimmer.common.geometry import Vec3
from glimmer.dogfood.app.common.jogger import IRobotXYZ, XYZRobotStub


class IMachineService(Protocol):
    def get_primary_nozzle_name(self) -> str: ...
    def get_primary_nozzle_reference_position(self) -> Vec3: ...
    def get_primary_nozzle_offset(self) -> Vec3: ...
    def set_primary_nozzle_offset(self, offset: Vec3): ...
    def clear_primary_nozzle_rotation(self): ...
    def create_primary_nozzle_robot(self) -> IRobotXYZ:
        """NOTE: This robot must work on head coordinates, not nozzle coordinates"""
        ...


@dataclass(kw_only=True)
class MachineServiceStub(IMachineService):
    name_: str = "primary"
    reference_position_: Vec3 = field(default_factory=Vec3)
    offset_: Vec3 = field(default_factory=Vec3)
    did_clear_rotation_: bool = False
    robot_: XYZRobotStub = field(init=False, default_factory=XYZRobotStub)

    @override
    def get_primary_nozzle_name(self):
        return self.name_

    @override
    def get_primary_nozzle_reference_position(self):
        return self.reference_position_

    @override
    def get_primary_nozzle_offset(self) -> Vec3:
        return self.offset_

    @override
    def set_primary_nozzle_offset(self, offset):
        self.offset_ = offset

    @override
    def clear_primary_nozzle_rotation(self):
        self.did_clear_rotation_ = True

    @override
    def create_primary_nozzle_robot(self):
        return self.robot_
