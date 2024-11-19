# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Any, Protocol, override

import pydantic
from attr import dataclass

from glimmer.common.math import Vec2D, Vec3D
from glimmer.common.math.angle import Angle
from glimmer.common.math.bbox3d import BBox3D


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


class MachineIOStub(IMachineIO):
    @dataclass
    class Event:
        action: str
        args: dict[str, Any]

    def __init__(self) -> None:
        super().__init__()
        self.events = []

    @override
    def set_movement_speed(self, velocity_mm_s: float, acceleration_mm_s2: float) -> None:
        self.events.append(
            self.Event("set_movement_speed", dict(velocity_mm_s=velocity_mm_s, acceleration_mm_s2=acceleration_mm_s2))
        )

    @override
    def home_xy(self) -> None:
        self.events.append(self.Event("home_xy", dict()))

    @override
    def home_z(self) -> None:
        self.events.append(self.Event("home_z", dict()))

    @override
    def move_safe_z(self) -> None:
        self.events.append(self.Event("move_safe_z", dict()))

    @override
    def move_xy(self, x: float, y: float) -> None:
        self.events.append(self.Event("move_xy", dict(x=x, y=y)))

    @override
    def move_nozzle_z(self, nozzle: str, z: float) -> None:
        self.events.append(self.Event("move_nozzle_z", dict(nozzle=nozzle, z=z)))

    @override
    def move_nozzle_r(self, nozzle: str, angle: Angle) -> None:
        self.events.append(self.Event("move_nozzle_r", dict(nozzle=nozzle, angle=angle)))

    @override
    def finish_moves(self) -> None:
        self.events.append(self.Event("finish_moves", dict()))

    @override
    def enable_vacuum(self, nozzle: str) -> None:
        self.events.append(self.Event("enable_vacuum", dict(nozzle=nozzle)))

    @override
    def disable_vacuum(self, nozzle: str) -> None:
        self.events.append(self.Event("disable_vacuum", dict(nozzle=nozzle)))

    @override
    def read_pressure(self, nozzle: str) -> float:
        self.events.append(self.Event("read_pressure", dict(nozzle=nozzle)))
        return 0
