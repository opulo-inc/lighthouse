# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, override

from glimmer.common.geometry import Vec3


class IMachineService(Protocol):
    def fallback_feeder_pick_position(self) -> Vec3: ...
    def check_feeder_presence(self, feeder: str) -> bool: ...
    def move_nozzle(self, nozzle: str, position: Vec3): ...


@dataclass(kw_only=True)
class MachineServiceStub(IMachineService):
    is_feeder_present_: bool = False
    nozzle_position_: Vec3 = Vec3()

    @override
    def fallback_feeder_pick_position(self) -> Vec3:
        return Vec3()

    @override
    def check_feeder_presence(self, feeder):
        return self.is_feeder_present_

    @override
    def move_nozzle(self, nozzle, position):
        self.nozzle_position_ = position
