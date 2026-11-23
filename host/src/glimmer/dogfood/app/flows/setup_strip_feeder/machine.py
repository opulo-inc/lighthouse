# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Vec2, Vec3


class IMachine(Protocol):
    def get_nozzle_position(self, nozzle: str) -> Vec3: ...
    def move_nozzle(self, nozzle: str, position: Vec3): ...
    def move_camera(self, position: Vec2): ...
    def move_nozzle_to_safe_z(self, nozzle: str): ...


def create_machine_stub():
    stub = pstub.create(IMachine)
    pstub.method(stub.get_nozzle_position).return_value = Vec3(3, 2, 1)
    pstub.method(stub.move_nozzle).return_value = None
    pstub.method(stub.move_camera).return_value = None
    pstub.method(stub.move_nozzle_to_safe_z).return_value = None
    return stub
