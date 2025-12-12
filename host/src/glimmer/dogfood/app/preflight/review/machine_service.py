# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, override

from glimmer.common.geometry import Vec2, Vec3


class IMachineService(Protocol):
    def get_visual_home_position(self) -> Vec2: ...
    def get_bottom_camera_position(self) -> Vec3: ...
    def get_bottom_camera_pixels_per_mm(self) -> float: ...
    def get_workplane_z(self) -> float: ...
    def get_primary_nozzle_offset(self) -> Vec3: ...
    def get_secondary_nozzle_offset(self) -> Vec3: ...

    def move_to_park(self) -> None: ...
    def move_head(self, position: Vec2) -> None: ...
    def move_nozzle(self, nozzle: str, position: Vec3) -> None: ...


@dataclass(kw_only=True, slots=True)
class MachineServiceStub(IMachineService):
    workplane_z_: float = 5
    visual_home_position_: Vec2 = Vec2()
    bottom_camera_position_: Vec3 = Vec3()
    bottom_camera_pixels_per_mm_: float = 0
    primary_nozzle_offset_: Vec3 = Vec3()
    secondary_nozzle_offset_: Vec3 = Vec3()
    head_position_: Vec2 = Vec2()
    nozzle_position_: Vec3 = Vec3()
    nozzle_: str = ""
    did_move_to_park_: bool = False

    @override
    def get_visual_home_position(self):
        return self.visual_home_position_

    @override
    def get_bottom_camera_position(self):
        return self.bottom_camera_position_

    @override
    def get_bottom_camera_pixels_per_mm(self):
        return self.bottom_camera_pixels_per_mm_

    @override
    def get_workplane_z(self):
        return self.workplane_z_

    @override
    def get_primary_nozzle_offset(self):
        return self.primary_nozzle_offset_

    @override
    def get_secondary_nozzle_offset(self):
        return self.secondary_nozzle_offset_

    @override
    def move_to_park(self):
        self.head_position_ = Vec2()
        self.nozzle_position_ = Vec3()
        self.did_move_to_park_ = True

    @override
    def move_head(self, position):
        self.head_position_ = position

    @override
    def move_nozzle(self, nozzle, position):
        self.nozzle_ = nozzle
        self.nozzle_position_ = position
