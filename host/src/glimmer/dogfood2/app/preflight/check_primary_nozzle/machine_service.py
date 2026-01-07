# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Vec3


class IMachineService(Protocol):
    def get_primary_nozzle_name(self) -> str: ...
    def get_primary_nozzle_reference_position(self) -> Vec3: ...
    def get_primary_nozzle_offset(self) -> Vec3: ...
    def confirm_primary_nozzle_offset(self, offset: Vec3): ...
    def clear_primary_nozzle_rotation(self): ...
    def move_primary_nozzle_uncalibrated(self, position: Vec3):
        """NOTE: XY should be head coordinates, not nozzle coordinates. Z should be the nozzle's Z."""


def create_machine_service_stub():
    stub = pstub.create(IMachineService)
    pstub.method(stub.get_primary_nozzle_name).return_value = "primary"
    pstub.method(stub.get_primary_nozzle_reference_position).return_value = Vec3()
    pstub.method(stub.get_primary_nozzle_offset).return_value = Vec3()
    pstub.method(stub.confirm_primary_nozzle_offset).return_value = None
    pstub.method(stub.clear_primary_nozzle_rotation).return_value = None
    pstub.method(stub.move_primary_nozzle_uncalibrated).return_value = None
    return stub
