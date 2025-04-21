# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from math import atan2
from typing import TYPE_CHECKING, Self, SupportsFloat, overload

import numpy as np

from ._vecbase import VecBase

if TYPE_CHECKING:
    from .angle import Angle


type TupleXY = tuple[float, float]
type Vec2DLike = Vec2D | TupleXY | tuple[float, float] | Sequence[float]


class Vec2D(VecBase, dimensions=2):
    """A 2-dimensional vector.

    NOTE: Like all geometric classes, Vec2D is immutable. Instance methods always return a new instance.
    """

    @overload
    def __init__(self, x: Vec2DLike): ...
    @overload
    def __init__(self, x: SupportsFloat, y: SupportsFloat): ...
    @overload
    def __init__(self, x: Vec2DLike | SupportsFloat, y: SupportsFloat | None = None): ...

    def __init__(self, x: Vec2DLike | SupportsFloat, y: SupportsFloat | None = None):
        """Creates a Vec2D from the given arguments:

        - If both `x` and `y` are `float`, returns `Vec2D(x, y)`.
        - If `x` is a `tuple[float, float]` or a sequence of `float`s of length `2`, returns `Vec2D(*x)`
        - If `x` is a `Vec2D`, returns `x`. (See note)
        - Otherwise raises a `ValueError`.

        NOTE: The case of `isinstance(x, Vec2D)` is handled by the metaclass, which avoids unnecessarily creating a
        new `Vec2D` instance.
        """
        match x:
            case SupportsFloat() if y is not None:
                super().__init__(x, y)
            case tuple() | Sequence() | Vec2D():
                # NOTE: The metaclass will always handle the Vec2D() case, but it's included here for completeness.
                super().__init__(*x)
            case np.ndarray():
                super().__init__(*x.flat)
            case _:
                clsname = self.__class__.__name__
                msg = f"{clsname}() expects either two floats, a tuple or sequence of two floats, or a {clsname}, received {x=!r} {y=!r}"
                raise ValueError(msg)

    @property
    def x(self) -> float:
        return self._elements[0]

    @property
    def y(self) -> float:
        return self._elements[1]

    def normal(self) -> Self:
        return self.__class__(-self.y, self.x)

    def angle(self) -> Angle:
        from .angle import Angle

        return Angle(radians=atan2(self.y, self.x))

    def rotate(self, angle: Angle) -> Vec2D:
        x0, y0 = self
        sin, cos = angle.sincos()
        x = x0 * cos - y0 * sin
        y = x0 * sin + y0 * cos

        return Vec2D(x, y)
