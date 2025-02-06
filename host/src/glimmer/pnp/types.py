# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pydantic

from glimmer.common.math import Vec2D, Vec3D
from glimmer.common.math.angle import Angle
from glimmer.common.math.matrix3 import Matrix3
from glimmer.vision import CameraPose


class NozzleConfig(pydantic.BaseModel):
    offset: Vec2D = Vec2D(0, 0)


class CameraConfig(pydantic.BaseModel):
    matrix: Matrix3 | None = None
    image_size: tuple[int, int] = (1280, 720)
    position: Vec2D = Vec2D(0, 0)
    pixels_per_mm: float = 1
    flip_y: bool = True
    settle_time: float = 2

    @classmethod
    def create_default_top(cls) -> CameraConfig:
        return CameraConfig(
            image_size=(1280, 720),
            position=Vec2D(0, 0),
            pixels_per_mm=76.800,
            flip_y=True,
        )

    @classmethod
    def create_default_bottom(cls) -> CameraConfig:
        return CameraConfig(
            image_size=(1280, 720),
            position=Vec2D(218.25, 141.40),
            pixels_per_mm=30.950,
            flip_y=True,
        )

    def pose(self) -> CameraPose:
        if self.matrix is not None:
            return CameraPose.create_from_camera_matrix(
                camera_matrix=self.matrix,
                position=self.position,
                image_size=self.image_size,
            )

        return CameraPose.create_from_known_properties(
            position=self.position,
            image_size=self.image_size,
            pixels_per_mm=self.pixels_per_mm,
            flip_y=self.flip_y,
        )


class PickAndPlaceConfig(pydantic.BaseModel):
    park_position: Vec2D = Vec2D(0, 0)
    homing_fiducial_position: Vec2D = Vec2D(218, 187)
    discard_position: Vec2D = Vec2D(0, 0)
    staging_plate_z: float = -5
    workplane_z: float = 5
    top_camera: CameraConfig = pydantic.Field(default_factory=CameraConfig.create_default_top)
    bottom_camera: CameraConfig = pydantic.Field(default_factory=CameraConfig.create_default_bottom)
    nozzles: dict[str, NozzleConfig] = pydantic.Field(
        default_factory=lambda: dict(
            left=NozzleConfig(offset=Vec2D(-23.655845458273046, -70.2266810676035)),
            right=NozzleConfig(offset=Vec2D(23.117, -70.350)),
        )
    )
    pick_dwell_time: float = 0.2
    place_dwell_time: float = 0.2


class NozzleState(pydantic.BaseModel):
    position: Vec3D = Vec3D(0, 0, 0)
    rotation: Angle = Angle(0)
    has_part: bool = False


class PickAndPlaceState(pydantic.BaseModel):
    connected: bool = False
    homed: bool = False
    xy_calibrated: bool = False
    xy_offset: Vec2D = Vec2D(0, 0)
    machine_position: Vec2D = Vec2D(0, 0)
    head_position: Vec2D = Vec2D(0, 0)
    nozzles: dict[str, NozzleState] = pydantic.Field(
        default_factory=lambda: dict(left=NozzleState(), right=NozzleState())
    )
