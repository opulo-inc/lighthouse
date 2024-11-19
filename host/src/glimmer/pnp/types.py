# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol

import pydantic

from glimmer.common.math import Vec2D, Vec3D
from glimmer.common.math.angle import Angle
from glimmer.common.math.bbox3d import BBox3D

from .errors import NotCalibratedError, NotConnectedError, NotHomedError


class PickAndPlaceConfig(pydantic.BaseModel):
    axes_limits: BBox3D = BBox3D(Vec3D(0, 0, 0), Vec3D(433, 487, 63))
    velocity_mm_s: float = 150
    acceleration_mm_s2: float = 3000
    park_location: Vec2D = Vec2D(0, 0)
    homing_fiducial_location: Vec2D = Vec2D(218.198, 187.419)
    discard_location: Vec2D = Vec2D(0, 0)
    top_camera_ppmm: float = 76.80001966080503
    nozzle_offsets: dict[str, Vec2D] = pydantic.Field(
        default_factory=lambda: dict(left=Vec2D(-23.54, -70.36), right=Vec2D(23.54, -70.35))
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

    def check_connected(self):
        if not self.connected:
            raise NotConnectedError()

    def check_homed(self):
        if not self.homed:
            raise NotHomedError()

    def check_xy_calibrated(self) -> Vec2D:
        if not self.xy_calibrated:
            raise NotCalibratedError()
        return self.xy_offset


class ICameraIO(Protocol):
    def get_top_camera_snapshot(self) -> bytes: ...


class IMachineIO(Protocol):
    def set_movement_speed(self, velocity_mm_s: float, acceleration_mm_s2: float) -> None: ...
    def home_xy(self) -> None: ...
    def home_z(self) -> None: ...
    def move_safe_z(self) -> None: ...
    def move_xy(self, x: float, y: float) -> None: ...
    def move_nozzle_z(self, nozzle: str, z: float) -> None: ...
    def move_nozzle_r(self, nozzle: str, angle: Angle) -> None: ...
    def finish_moves(self) -> None: ...
    def enable_vacuum(self, nozzle: str) -> None: ...
    def disable_vacuum(self, nozzle: str) -> None: ...
    def read_pressure(self, nozzle: str) -> float: ...
