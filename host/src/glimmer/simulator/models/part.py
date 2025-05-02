# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import functools
from dataclasses import dataclass
from pathlib import Path

from glimmer.common import resources
from glimmer.common.canvas2d import ImageBitmap
from glimmer.common.geometry import (
    AngleOrDegrees,
    BBox2,
    BBox3,
    Matrix3,
    OBBox2,
    Vec2,
    Vec2Like,
    Vec3,
)

_RESOURCES_ROOT = resources.package_path("resources", anchor="glimmer.simulator")


@dataclass(kw_only=True)
class PartInfo:
    name: str = ""
    width: float = 0
    height: float = 0
    thickness: float = 0
    anchor: Vec2Like = (0, 0)
    pixels_per_mm: float = 0

    _top_image_path: Path
    _bottom_image_path: Path

    @classmethod
    @functools.lru_cache
    def load(cls, name: str) -> PartInfo:
        root = _RESOURCES_ROOT / f"parts/{name}"
        info = resources.read_toml(root / "part.toml")
        part = cls(
            name=info["name"],
            width=info["width"],
            height=info["height"],
            thickness=info["thickness"],
            anchor=tuple(info["anchor"]),
            pixels_per_mm=info["pixels_per_mm"],
            _top_image_path=root / "top.png",
            _bottom_image_path=root / "bottom.png",
        )
        return part

    @classmethod
    @functools.cache
    def list(cls) -> list[str]:
        tomls = resources.path("parts").glob("**/part.toml")
        return sorted([info.parent.name for info in tomls])

    @functools.cached_property
    def top_image(self) -> ImageBitmap:
        return resources.read_image(self._top_image_path)

    @functools.cached_property
    def bottom_image(self) -> ImageBitmap:
        return resources.read_image(self._bottom_image_path)

    def bbox2(self):
        return BBox2.create_center_and_size(self.anchor, (self.width, self.height))

    def bbox3(self):
        bb2 = self.bbox2()
        return BBox3(Vec3(bb2.start, 0), Vec3(bb2.end, self.thickness))


@dataclass(kw_only=True)
class PartModel:
    info: PartInfo | None
    position: Vec2Like = (0, 0)
    rotation: AngleOrDegrees = 0
    pose_: Matrix3 | None = None
    z: float = 0

    @classmethod
    def create(
        cls,
        info: PartInfo | str,
        position: Vec2Like,
        rotation: AngleOrDegrees = 0,
        z_top: float | None = None,
        z_bottom: float | None = None,
    ):
        if isinstance(info, str):
            info = PartInfo.load(info)

        if z_bottom is not None:
            z = z_bottom + info.thickness
        else:
            z = z_top or 0

        return cls(
            info=info,
            position=position,
            rotation=rotation,
            z=z,
        )

    def xy(self) -> Vec2:
        return Vec2(self.position)

    def xyz(self) -> Vec3:
        return Vec3(self.xy(), self.z)

    def pose(self) -> Matrix3:
        if self.pose_ is not None:
            return self.pose_
        return Matrix3.create_translation(self.xy()) @ Matrix3.create_rotation(self.rotation)

    def posed_obb(self) -> OBBox2:
        if self.info is None:
            return OBBox2.create_empty()

        pose = self.pose()
        bb = self.info.bbox2()
        obb = OBBox2.create_from_bbox2(bb)
        return obb.transform(pose)

    def posed_bb3(self) -> BBox3:
        if self.info is None:
            return BBox3.create_empty()

        # NOTE: This isn't a "perfect" bounding box because we don't have an OBBox3 class, so this just approximates
        # it using the bounding BBox2 of the posed OBBox2.
        posed_obb: OBBox2 = self.posed_obb()

        z = self.z
        thickness = self.info.thickness

        bb2 = posed_obb.bbox2
        bb3 = BBox3(Vec3(bb2.start, z), Vec3(bb2.end, z - thickness))
        return bb3
