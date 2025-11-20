# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final, override

from glimmer.common.geometry import Angle, Vec2, Vec3

from .robot import IRobot, TupleXYR


@dataclass(kw_only=True, slots=True)
class RobotStub[PositionT](IRobot[PositionT]):
    position_: PositionT
    history_: list[PositionT | SafeZMoveType] = field(init=False, default_factory=list, repr=False)

    @override
    def position(self) -> PositionT:
        return self.position_

    @override
    def move_safe_z(self):
        self.history_.append(SAFE_Z_MOVE)

    @override
    def move(self, position: PositionT):
        self.position_ = position
        self.history_.append(position)


class SafeZMoveType:
    pass


SAFE_Z_MOVE: Final[SafeZMoveType] = SafeZMoveType()


@dataclass(kw_only=True, slots=True)
class XYRobotStub(RobotStub[Vec2]):
    position_: Vec2 = Vec2()


@dataclass(kw_only=True, slots=True)
class XYZRobotStub(RobotStub[Vec3]):
    position_: Vec3 = Vec3()


@dataclass(kw_only=True, slots=True)
class XYRRobotStub(RobotStub[TupleXYR]):
    position_: TupleXYR = (Vec2(), Angle())
