# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, override

from glimmer.common.geometry import Vec3


class IMachineService(Protocol):
    def get_primary_nozzle_name(self) -> str: ...
    def get_primary_nozzle_reference_position(self) -> Vec3: ...
    def get_primary_nozzle_offset(self) -> Vec3: ...
    def set_primary_nozzle_offset(self, offset: Vec3): ...
    def clear_primary_nozzle_rotation(self): ...
    def move_primary_nozzle_uncalibrated(self, position: Vec3):
        """NOTE: XY should be head coordinates, not nozzle coordinates. Z should be the nozzle's Z."""


@dataclass(kw_only=True)
class MachineServiceStub(IMachineService):
    name_: str = "primary"
    reference_position_: Vec3 = field(default_factory=Vec3)
    offset_: Vec3 = field(default_factory=Vec3)
    did_clear_rotation_: bool = False
    nozzle_position_: Vec3 = Vec3()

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
    def move_primary_nozzle_uncalibrated(self, position: Vec3):
        self.nozzle_position_ = position
