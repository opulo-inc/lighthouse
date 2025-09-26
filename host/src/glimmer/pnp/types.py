# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pydantic

from glimmer.common.geometry import Angle, CameraPose, Matrix3, Vec2, Vec3


class NozzleSettings(pydantic.BaseModel):
    offset: Vec2 = Vec2(0, 0)
    pick_z: float = 4.8
    place_z: float = 4.8


class CameraSettings(pydantic.BaseModel):
    matrix: Matrix3 | None = None
    image_size: tuple[int, int] = (1280, 720)
    position: Vec2 = Vec2(0, 0)
    pixels_per_mm: float = 1
    flip_y: bool = True
    settle_time: float = 0.5
    # TODO: Should this default to safe_z?
    focal_plane_z: float = 63 / 2

    @classmethod
    def create_default_top(cls) -> CameraSettings:
        return CameraSettings(
            image_size=(1280, 720),
            position=Vec2(0, 0),
            pixels_per_mm=76.800,
            flip_y=True,
        )

    @classmethod
    def create_default_bottom(cls) -> CameraSettings:
        return CameraSettings(
            image_size=(1280, 720),
            position=Vec2(218.25, 141.40),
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

    park_position: Vec2 = Vec2(0, 0)
    homing_fiducial_position: Vec2 = Vec2(218, 187)
    discard_position: Vec2 = Vec2(0, 0)
    staging_plate_z: float = -5
    workplane_z: float = 5
    top_camera: CameraSettings = pydantic.Field(default_factory=CameraSettings.create_default_top)
    bottom_camera: CameraSettings = pydantic.Field(default_factory=CameraSettings.create_default_bottom)
    nozzles: dict[str, NozzleSettings] = pydantic.Field(
        default_factory=lambda: dict(
            left=NozzleSettings(offset=Vec2(-23.117, -70.350)),
            right=NozzleSettings(offset=Vec2(23.117, -70.350)),
        )
    )
    pick_dwell_time: float = 0.2
    place_dwell_time: float = 0.2


class NozzleState(pydantic.BaseModel):
    position: Vec3 = Vec3(0, 0, 0)
    rotation: Angle = Angle(degrees=0)
    is_vacuum_enabled: bool = False
    has_part: bool = False
    has_part_pose: bool = False
    # This is offset from the *head* to the part. This is done to avoid cumulative errors with going from head -> nozzle
    # part.
    part_offset: Vec2 = Vec2(0, 0)
    part_rotation: Angle = Angle(degrees=0)


class PickAndPlaceState(pydantic.BaseModel):
    connected: bool = False
    homed: bool = False
    xy_calibrated: bool = False
    xy_offset: Vec2 = Vec2(0, 0)
    machine_position: Vec2 = Vec2(0, 0)
    head_position: Vec2 = Vec2(0, 0)
    nozzles: dict[str, NozzleState] = pydantic.Field(
        default_factory=lambda: dict(left=NozzleState(), right=NozzleState())
    )
