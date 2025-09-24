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
    BBox2,
    BBox3,
    Vec2Like,
    Vec3,
)

from ._resources import RESOURCES_ROOT

_PARTS_ROOT = RESOURCES_ROOT / "parts"


@dataclass(kw_only=True)
class PartDefinition:
    """Holds invariant information about a part. Multiple `Part` instances can be created that reference the same
    `PartDefinition`. `Part` holds the instance-specific data (postion, etc.)."""

    name: str = ""
    width: float = 0
    height: float = 0
    thickness: float = 0
    anchor: Vec2Like = (0, 0)
    pixels_per_mm: float = 0

    _top_image_path: Path
    _bottom_image_path: Path

    @classmethod
    def create(cls, name_or_definition: str | PartDefinition) -> PartDefinition:
        match name_or_definition:
            case str() as name:
                return cls.load(name)
            case PartDefinition() as definition:
                return definition

    @classmethod
    @functools.lru_cache
    def load(cls, name: str) -> PartDefinition:
        root = _PARTS_ROOT / name
        tomldata = resources.read_toml(root / "part.toml")
        part = cls(
            name=tomldata["name"],
            width=tomldata["width"],
            height=tomldata["height"],
            thickness=tomldata["thickness"],
            anchor=tuple(tomldata["anchor"]),
            pixels_per_mm=tomldata["pixels_per_mm"],
            _top_image_path=root / "top.png",
            _bottom_image_path=root / "bottom.png",
        )
        return part

    @classmethod
    @functools.cache
    def list(cls) -> list[str]:
        tomls = _PARTS_ROOT.glob("**/part.toml")
        return sorted([path.parent.name for path in tomls])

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
