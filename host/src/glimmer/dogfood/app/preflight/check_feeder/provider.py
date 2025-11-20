# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol

from glimmer.common.geometry.vec3 import Vec3
from glimmer.dogfood.app.common.jogger import IRobotXYZ


class IProvider(Protocol):
    def fallback_feeder_pick_xyz(self) -> Vec3: ...
    def create_feeder_pick_xyz_robot(self, nozzle: str) -> IRobotXYZ: ...
    def check_feeder_presence(self, feeder: str) -> bool: ...
