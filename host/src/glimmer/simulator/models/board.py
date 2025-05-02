# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import functools
from dataclasses import dataclass

from glimmer.common import resources
from glimmer.common.canvas2d.skia import SkiaSVGImage
from glimmer.common.geometry import (
    AngleOrDegrees,
    BBox2,
    BBox3,
    OBBox2,
    Vec2,
    Vec2Like,
    Vec3,
)
from glimmer.pnp.board_pose import BoardPose

type TupleRGBA8 = tuple[int, int, int, int]
type TupleXYZAB = tuple[float, float, float, float, float]

_RESOURCES_ROOT = resources.package_path("resources", anchor="glimmer.simulator")


@dataclass(kw_only=True)
class BoardInfo:
    name: str = ""
    width: float = 0
    height: float = 0
    # NOTE: origin is from the bottom-left of the board.
    origin: Vec2Like = (0, 0)
    thickness: float = 1.6
    image: SkiaSVGImage

    @classmethod
    @functools.lru_cache
    def load(cls, name: str) -> BoardInfo:
        root = _RESOURCES_ROOT / f"boards/{name}"
        info = resources.read_toml(root / "board.toml")
        image_path = root / info["image"]
        image = SkiaSVGImage.load(image_path)

        width = info.get("width", image.intrinsic_width)
        height = info.get("height", image.intrinsic_height)

        assert width > 0
        assert height > 0

        board = cls(
            name=info["name"],
            width=width,
            height=height,
            image=image,
            thickness=info.get("thickness", 1.6),
            origin=tuple(info.get("origin", (0, 0))),
        )
        return board

    def size(self):
        return self.width, self.height

    def bbox2(self):
        return BBox2.create_center_and_size(self.origin, (self.width, self.height))

    def bbox3(self):
        bb2 = self.bbox2()
        return BBox3(Vec3(bb2.start.x, bb2.start.y, 0), Vec3(bb2.end.x, bb2.end.y, self.thickness))


@dataclass(kw_only=True)
class BoardModel:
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
