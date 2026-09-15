# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from glimmer.common.geometry import Vec2, Vec3


@dataclass(kw_only=True, slots=True)
class Calibration:
    # NOTE: The measured visual home position is not included here, as it's a transient value that is only valid during
    # the current session. The remainder the values should be (mostly) consistent across sessions, and are in fact
    # derived from the nominal visual home position. If this is changed, it invalidates all other calibration values!
    nominal_visual_home_position: Vec2 = Vec2()
    bottom_camera_position: Vec3 = Vec3()
    bottom_camera_pixels_per_mm: float = 1
    primary_nozzle_offset: Vec3 = Vec3()
    secondary_nozzle_offset: Vec3 = Vec3()
    workplane_z: float = 0

    @property
    def primary_nozzle_reference_position(self) -> Vec3:
        return Vec3(
            self.nominal_visual_home_position,
            self.workplane_z,
        )


class IReader(Protocol):
    def get(self) -> Calibration | None: ...


class IWriter(IReader, Protocol):
    def save(self, value: Calibration) -> Calibration: ...
