# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.pnp.pnp import PickAndPlace

from .jogger import IRobot, TupleXYR

"""Concrete jogger robot implementations based on `PickAndPlace`."""

# TODO: This shares a lot of similarities with pnp's robot classes, especially if you think of splitting
# this up into specific joggers by type. There may be an opportunity to re-use Robots or combine them.


@dataclass
class PnPHeadXYRobot(IRobot[Vec2]):
    pnp: PickAndPlace
    uncalibrated: bool = False

    @override
    def position(self) -> Vec2:
        return self.pnp.head_position()

    @override
    def move_safe_z(self):
        self.pnp.move_safe_z()

    @override
    def move(self, position: Vec2):
        if self.uncalibrated:
            self.pnp.move_xy_uncalibrated(*position, safe_z=True)
        else:
            self.pnp.move_xy(*position, safe_z=True)


@dataclass
class PnPNozzleXYCalibrationRobot(IRobot[Vec2]):
    pnp: PickAndPlace
    nozzle: str

    @override
    def position(self) -> Vec2:
        return self.pnp.head_position()

    @override
    def move_safe_z(self):
        self.pnp.move_safe_z()

    @override
    def move(self, position: Vec2):
        self.pnp.move_xy(*position, safe_z=True)


@dataclass
class PnPNozzleXYZCalibrationRobot(IRobot[Vec3]):
    pnp: PickAndPlace
    nozzle: str

    @override
    def position(self) -> Vec3:
        return Vec3(self.pnp.head_position(), self.pnp.nozzle_position(self.nozzle).z)

    @override
    def move_safe_z(self):
        self.pnp.move_safe_z()

    @override
    def move(self, position: Vec3):
        self.pnp.move_xy(*position.xy, safe_z=False)
        self.pnp.move_nozzle_z(self.nozzle, position.z)


@dataclass
class _PnPNozzleRobotBase[PositionT](IRobot[PositionT]):
    pnp: PickAndPlace
    nozzle: str
    safe_z: bool = True

    def xyzr(self) -> tuple[Vec3, Angle]:
        xyz = self.pnp.nozzle_position(self.nozzle)
        r = self.pnp.nozzle_rotation(self.nozzle)
        return xyz, r

    @override
    def move_safe_z(self):
        self.pnp.move_safe_z()

    def move_xy(self, xy: Vec2):
        self.pnp.move_nozzle_xy(self.nozzle, xy.x, xy.y, safe_z=self.safe_z)

    def move_xyz(self, xyz: Vec3):
        self.pnp.move_nozzle_xy(self.nozzle, xyz.x, xyz.y, safe_z=self.safe_z)
        self.pnp.move_nozzle_z(self.nozzle, z=xyz.z)

    def move_xyr(self, xy: Vec2, r: Angle):
        self.pnp.move_nozzle_xy(self.nozzle, xy.x, xy.y, safe_z=self.safe_z)
        self.pnp.rotate_nozzle(self.nozzle, r)


@dataclass
class PnPNozzleXYZRobot(_PnPNozzleRobotBase[Vec3]):
    @override
    def position(self) -> Vec3:
        xyz, _ = self.xyzr()
        return xyz

    @override
    def move(self, position: Vec3):
        self.move_xyz(position)


@dataclass
class PnPNozzleXYRRobot(_PnPNozzleRobotBase[TupleXYR]):
    @override
    def position(self) -> TupleXYR:
        xyz, r = self.xyzr()
        return (xyz.xy, r)

    @override
    def move(self, position: TupleXYR):
        self.move_xyr(*position)
