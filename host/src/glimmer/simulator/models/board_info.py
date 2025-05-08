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
class BoardInfo:
    """Holds invariant information about a board. Multiple `Board` instances can be created that reference the same
    `BoardInfo`. `Board` holds the instance-specific data (postion, etc.)."""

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
        root = _BOARDS_ROOT / name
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
