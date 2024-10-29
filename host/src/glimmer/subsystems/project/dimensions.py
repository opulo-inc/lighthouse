# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Literal

from .base import BaseModel

type Side = Literal["front", "back"]


class Dimension3D(BaseModel):
    x: float = 0
    y: float = 0
    z: float = 0


class Location2D(BaseModel):
    x: float = 0
    y: float = 0
    rotation: float = 0


class SidedLocation2D(Location2D):
    side: Side = "front"


class Location3D(BaseModel):
    x: float = 0
    y: float = 0
    z: float = 0
