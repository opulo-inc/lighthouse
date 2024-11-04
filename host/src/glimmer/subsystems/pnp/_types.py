# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Literal, Protocol

import pydantic

from glimmer.common.math import Vec2D, Vec3D
from glimmer.common.math.angle import Angle
from glimmer.common.math.bbox3d import BBox3D
from glimmer.common.result import Err, Ok, Result


class PickAndPlaceError(Exception):
    pass


class InvalidStateError(PickAndPlaceError):
    pass


class InvalidActionError(PickAndPlaceError):
    pass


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

    def check_connected(self) -> Result[Literal[True], InvalidStateError]:
        if self.connected:
            return Ok(value=True)
        return Err(InvalidStateError("Machine not connected"))

    def check_homed(self) -> Result[Literal[True], InvalidStateError]:
        if self.homed:
            return Ok(value=True)
        return Err(InvalidStateError("Machine has not been homed"))

    def check_xy_calibrated(self) -> Result[Vec2D, InvalidStateError]:
        if self.xy_calibrated:
            return Ok(self.xy_offset)
        return Err(InvalidStateError("X/Y offset not measured"))


class IPickAndPlaceActions(Protocol):
    def apply_velocity_and_acceleration(self, velocity: float, acceleration: float) -> None: ...
    def home_xy(self) -> None: ...
    def home_z(self) -> None: ...
    def move_safe_z(self) -> None: ...
    def move_xy(self, x: float, y: float) -> None: ...
    def move_nozzle_z(self, nozzle: str, z: float) -> None: ...
    def rotate_nozzle(self, nozzle: str, angle: Angle) -> None: ...
    def finish_moves(self) -> None: ...
    def enable_vacuum(self, nozzle: str) -> None: ...
    def disable_vacuum(self, nozzle: str) -> None: ...
    def get_top_camera_snapshot(self) -> bytes: ...
