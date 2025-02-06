# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import ClassVar

import pydantic

from glimmer.common.math import Vec2D, Vec3D
from glimmer.common.math.angle import Angle
from glimmer.common.math.matrix3 import Matrix3
from glimmer.vision import CameraPose


class NozzleSettings(pydantic.BaseModel):
    offset: Vec2D = Vec2D(0, 0)


class CameraSettings(pydantic.BaseModel):
    matrix: Matrix3 | None = None
    image_size: tuple[int, int] = (1280, 720)
    position: Vec2D = Vec2D(0, 0)
    pixels_per_mm: float = 1
    flip_y: bool = True
    settle_time: float = 2

    @classmethod
    def create_default_top(cls) -> CameraSettings:
        return CameraSettings(
            image_size=(1280, 720),
            position=Vec2D(0, 0),
            pixels_per_mm=76.800,
            flip_y=True,
        )

    @classmethod
    def create_default_bottom(cls) -> CameraSettings:
        return CameraSettings(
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


class PickAndPlaceSettings(pydantic.BaseModel):
    """Container for all pick and place related settings, loaded/saved to the `[pnp]` section of the
    settings.toml file."""

    SETTINGS_SECTION: ClassVar[str] = "pnp"

    park_position: Vec2D = Vec2D(0, 0)
    homing_fiducial_position: Vec2D = Vec2D(218, 187)
    discard_position: Vec2D = Vec2D(0, 0)
    staging_plate_z: float = -5
    workplane_z: float = 5
    top_camera: CameraSettings = pydantic.Field(default_factory=CameraSettings.create_default_top)
    bottom_camera: CameraSettings = pydantic.Field(default_factory=CameraSettings.create_default_bottom)
    nozzles: dict[str, NozzleSettings] = pydantic.Field(
        default_factory=lambda: dict(
            left=NozzleSettings(offset=Vec2D(-23.655845458273046, -70.2266810676035)),
            right=NozzleSettings(offset=Vec2D(23.117, -70.350)),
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
