# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from decimal import Decimal
from math import atan2
from typing import Literal, Self

from ._vecbase import VecBase
from .angle import Angle


class Vec2D(VecBase[Literal[2]]):
    @property
    def x(self) -> Decimal:
        return self[0]

    @property
    def y(self) -> Decimal:
        return self[1]

    def normal(self) -> Self:
        return self.__class__(-self.y, self.x)

    def angle(self) -> Angle:
        return Angle(atan2(self.y, self.x))
