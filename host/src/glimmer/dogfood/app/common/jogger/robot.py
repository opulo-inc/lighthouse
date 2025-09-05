# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol

from glimmer.common.geometry import Angle, Vec2, Vec3


class IRobot[PositionT](Protocol):
    def position(self) -> PositionT: ...
    def move_safe_z(self): ...
    def move(self, position: PositionT): ...


type TupleXYR = tuple[Vec2, Angle]
type IRobotXY = IRobot[Vec2]
type IRobotXYZ = IRobot[Vec3]
type IRobotXYR = IRobot[TupleXYR]
