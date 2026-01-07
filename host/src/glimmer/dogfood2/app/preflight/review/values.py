# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

from glimmer.common.geometry import Vec2, Vec3


@dataclass(kw_only=True, frozen=True, slots=True)
class CalibrationInfo:
    visual_home_position: Vec2 = Vec2()
    bottom_camera_position: Vec3 = Vec3()
    bottom_camera_pixels_per_mm: float = 0
    primary_nozzle_offset: Vec3 = Vec3()
    secondary_nozzle_offset: Vec3 = Vec3()
    workplane_z: float = 0
