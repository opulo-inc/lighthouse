# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

from glimmer.common.geometry import AngleOrDegrees, OBBox2, Vec2, Vec2Like
from glimmer.pnp.board_pose import BoardPose

from .board_info import BoardInfo


@dataclass(kw_only=True)
class Board:
    """An instance of a board."""

    info: BoardInfo
    position: Vec2Like
    rotation: AngleOrDegrees = 0

    @classmethod
    def create(cls, info: BoardInfo | str, position: Vec2Like, rotation: AngleOrDegrees = 0):
        if isinstance(info, str):
            info = BoardInfo.load(info)

        return cls(
            info=info,
            position=position,
            rotation=rotation,
        )

    @classmethod
    def create_datum(cls, position: Vec2Like = (200, 200)):
        return cls.create(
            info="datum",
            position=position,
            rotation=0,
        )

    def pose(self) -> BoardPose:
        return BoardPose.create_from_position_and_rotation(position=self.position, rotation=self.rotation)

    def posed_obb(self) -> OBBox2:
        origin = Vec2(self.info.origin)
        size = Vec2(self.info.size())
        center = size.scale(0.5) - origin
        bb = OBBox2(center, size, 0)
        pose = self.pose()
        bb = bb.transform(pose.world.reverse)
        return bb
