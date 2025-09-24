# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

from glimmer.common.geometry import AngleOrDegrees, OBBox2, Vec2, Vec2Like
from glimmer.pnp.board_pose import BoardPose

from ._name_generator import NameGenerator
from .board_definition import BoardDefinition

_NAME_GENERATOR = NameGenerator(prefix="board:")


@dataclass(kw_only=True, slots=True)
class Board:
    """An instance of a board."""

    name: str
    definition: BoardDefinition
    position: Vec2Like
    rotation: AngleOrDegrees = 0

    @classmethod
    def create(
        cls,
        *,
        definition: BoardDefinition | str,
        name: str | None = None,
        position: Vec2Like,
        rotation: AngleOrDegrees = 0,
    ):
        if isinstance(definition, str):
            definition = BoardDefinition.load(definition)

        return cls(
            name=name or _NAME_GENERATOR(),
            definition=definition,
            position=position,
            rotation=rotation,
        )

    @classmethod
    def create_datum(cls, position: Vec2Like = (200, 200)):
        return cls.create(
            definition="datum",
            position=position,
            rotation=0,
        )

    def pose(self) -> BoardPose:
        return BoardPose.create_from_position_and_rotation(position=self.position, rotation=self.rotation)

    def posed_obb(self) -> OBBox2:
        origin = Vec2(self.definition.origin)
        size = Vec2(self.definition.size())
        center = size.scale(0.5) - origin
        bb = OBBox2(center, size, 0)
        pose = self.pose()
        bb = bb.transform(pose.world.reverse)
        return bb
