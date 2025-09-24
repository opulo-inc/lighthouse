# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import functools
from dataclasses import dataclass

from glimmer.common import resources
from glimmer.common.canvas2d.skia import SkiaSVGImage
from glimmer.common.geometry import Vec2Like

from ._resources import RESOURCES_ROOT

_BOARDS_ROOT = RESOURCES_ROOT / "boards"


@dataclass(kw_only=True)
class BoardDefinition:
    """Holds invariant information about a board. Multiple `Board` instances can be created that reference the same
    `BoardDefinition`. `Board` holds the instance-specific data (postion, etc.)."""

    name: str = ""
    width: float = 0
    height: float = 0
    # NOTE: origin is from the bottom-left of the board.
    origin: Vec2Like = (0, 0)
    thickness: float = 1.6
    image: SkiaSVGImage

    @classmethod
    def create(cls, name_or_definition: str | BoardDefinition) -> BoardDefinition:
        match name_or_definition:
            case str() as name:
                return cls.load(name)
            case BoardDefinition() as definition:
                return definition

    @classmethod
    @functools.lru_cache
    def load(cls, name: str) -> BoardDefinition:
        root = _BOARDS_ROOT / name
        tomldata = resources.read_toml(root / "board.toml")
        image_path = root / tomldata["image"]
        image = SkiaSVGImage.load(image_path)

        width = tomldata.get("width", image.intrinsic_width)
        height = tomldata.get("height", image.intrinsic_height)

        assert width > 0
        assert height > 0

        board = cls(
            name=tomldata["name"],
            width=width,
            height=height,
            image=image,
            thickness=tomldata.get("thickness", 1.6),
            origin=tuple(tomldata.get("origin", (0, 0))),
        )
        return board

    def size(self):
        return self.width, self.height
