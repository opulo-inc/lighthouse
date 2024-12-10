# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pydantic

from glimmer.common.math import Vec2D, Vec3D
from glimmer.common.math.angle import Angle


class NozzleConfig(pydantic.BaseModel):
    offset: Vec2D = Vec2D(0, 0)


class PickAndPlaceConfig(pydantic.BaseModel):
    park_location: Vec2D = Vec2D(0, 0)
    homing_fiducial_location: Vec2D = Vec2D(218.198, 187.419)
    discard_location: Vec2D = Vec2D(0, 0)
    top_camera_ppmm: float = 76.80001966080503
    staging_plate_z: float = -5
    workplane_z: float = 5
    nozzles: dict[str, NozzleConfig] = pydantic.Field(
        default_factory=lambda: dict(
            left=NozzleConfig(offset=Vec2D(-23.117, -70.262)),
            right=NozzleConfig(offset=Vec2D(23.117, -70.350)),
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
