# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol

from glimmer.common import protocol_stub as pstub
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


def create_machine_service_stub() -> IMachineService:
    stub = pstub.create(IMachineService)
    pstub.method(stub.get_visual_home_position).return_value = Vec2()
    pstub.method(stub.get_bottom_camera_position).return_value = Vec3()
    pstub.method(stub.get_bottom_camera_pixels_per_mm).return_value = 1
    pstub.method(stub.get_workplane_z).return_value = 0
    pstub.method(stub.get_primary_nozzle_offset).return_value = Vec3()
    pstub.method(stub.get_secondary_nozzle_offset).return_value = Vec3()
    pstub.method(stub.move_to_park).return_value = None
    pstub.method(stub.move_head).return_value = None
    pstub.method(stub.move_nozzle).return_value = None
    return stub
