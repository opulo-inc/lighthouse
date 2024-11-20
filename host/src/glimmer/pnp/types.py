# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol, override

import pydantic

from glimmer.common.math import Vec2D, Vec3D
from glimmer.common.math.angle import Angle
from glimmer.common.math.bbox3d import BBox3D


class NozzleConfig(pydantic.BaseModel):
    offset: Vec2D = Vec2D(0, 0)


class PickAndPlaceConfig(pydantic.BaseModel):
    axes_limits: BBox3D = BBox3D(Vec3D(0, 0, 0), Vec3D(433, 487, 63))
    velocity_mm_s: float = 150
    acceleration_mm_s2: float = 3000
    park_location: Vec2D = Vec2D(0, 0)
    homing_fiducial_location: Vec2D = Vec2D(218.198, 187.419)
    discard_location: Vec2D = Vec2D(0, 0)
    top_camera_ppmm: float = 76.80001966080503
    nozzles: dict[str, NozzleConfig] = pydantic.Field(
        default_factory=lambda: dict(
            left=NozzleConfig(offset=Vec2D(-23.54, -70.36)),
            right=NozzleConfig(offset=Vec2D(23.54, -70.35)),
        )
    )


class NozzleState(pydantic.BaseModel):
    location: Vec3D = Vec3D(0, 0, 0)
    rotation: Angle = Angle(0)
    has_part: bool = False


class PickAndPlaceState(pydantic.BaseModel):
    connected: bool = False
    homed: bool = False
    xy_calibrated: bool = False
    xy_offset: Vec2D = Vec2D(0, 0)
    machine_location: Vec2D = Vec2D(0, 0)
    head_location: Vec2D = Vec2D(0, 0)
    nozzles: dict[str, NozzleState] = pydantic.Field(
        default_factory=lambda: dict(left=NozzleState(), right=NozzleState())
    )


class ICameraIO(Protocol):
    def get_top_camera_snapshot(self) -> bytes: ...


class CameraIOStub(ICameraIO):
    top_snapshot: bytes | None = None

    def __init__(self):
        super().__init__()
        self.top_snapshot = None

    @override
    def get_top_camera_snapshot(self) -> bytes:
        if self.top_snapshot is None:
            msg = "No snapshot available"
            raise ValueError(msg)
        return self.top_snapshot
