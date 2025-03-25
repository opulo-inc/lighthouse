# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast

from glimmer.common.geometry import Vec2D


@dataclass(slots=True, kw_only=True)
class PlacementInfo:
    reference: str
    value: str
    package: str
    position: Vec2D
    rotation: float
    side: Literal["top", "bottom"]


def load_placement_file(path: Path) -> dict[str, PlacementInfo]:
    # # Ref     Val        Package                    PosX       PosY       Rot  Side
    # D1        LED_Small  LED_0603_1608Metric     37.5000    47.5000    0.0000  top

    results = {}

    for line in path.read_text().splitlines():
        if line.startswith("#"):
            continue
        parts = re.split(r"\s+", line)
        ref, val, package, x, y, rot, side = parts

        results[ref] = PlacementInfo(
            reference=ref,
            value=val,
            package=package,
            position=Vec2D(float(x), float(y)),
            rotation=float(rot),
            side=cast(Literal["top", "bottom"], side),
        )

    return results
