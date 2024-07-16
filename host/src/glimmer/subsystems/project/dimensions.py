# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from decimal import Decimal
from typing import Literal

from .base import BaseModel

type Side = Literal["front", "back"]


class Dimension3D(BaseModel):
    x: Decimal = Decimal(0)
    y: Decimal = Decimal(0)
    z: Decimal = Decimal(0)


class Location2D(BaseModel):
    x: Decimal = Decimal(0)
    y: Decimal = Decimal(0)
    rotation: Decimal = Decimal(0)


class SidedLocation2D(Location2D):
    side: Side = "front"


class Location3D(BaseModel):
    x: Decimal = Decimal(0)
    y: Decimal = Decimal(0)
    z: Decimal = Decimal(0)
