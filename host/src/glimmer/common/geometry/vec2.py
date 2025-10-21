# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from math import atan2
from typing import TYPE_CHECKING, Self, SupportsFloat, overload

import numpy as np

from glimmer.common.geometry.angle import AngleOrDegrees

from ._vecbase import VecBase

if TYPE_CHECKING:
    from .angle import Angle


type TupleXY = tuple[float, float]
type Vec2Like = Vec2 | TupleXY | tuple[float, float] | Sequence[float]


class Vec2(VecBase, dimensions=2):
    """A 2-dimensional vector.

    NOTE: Like all geometric classes, Vec2 is immutable. Instance methods always return a new instance.
    """

    @overload
    def __init__(self, /): ...
    @overload
    def __init__(self, x: Vec2Like, /): ...
    @overload
    def __init__(self, x: SupportsFloat, y: SupportsFloat, /): ...
    @overload
    def __init__(self, x: Vec2Like | SupportsFloat, y: SupportsFloat | None = None, /): ...

    def __init__(self, x: Vec2Like | SupportsFloat | None = None, y: SupportsFloat | None = None, /):
        """Creates a Vec2 from the given arguments:

        - If both `x` and `y` are `float`, returns `Vec2(x, y)`.
        - If `x` is a `tuple[float, float]` or a sequence of `float`s of length `2`, returns `Vec2(*x)`
        - If `x` is a `Vec2`, returns `x`. (See note)
        - Otherwise raises a `ValueError`.

        NOTE: The case of `isinstance(x, Vec2)` is handled by the metaclass, which avoids unnecessarily creating a
        new `Vec2` instance.
        """
        match x:
            case SupportsFloat() if y is not None:
                super().__init__(x, y)
            case tuple() | Sequence() | Vec2():
                # NOTE: The metaclass will always handle the Vec2() case, but it's included here for completeness.
                super().__init__(*x)
            case np.ndarray():
                super().__init__(*x.flat)
            case None if y is None:
                super().__init__(0, 0)
            case _:
                # NOTE: Always call superclass __init__ before raising exceptions to prevent errors if __repr__/__str__
                # is called while printing the backtrace.
                super().__init__(0, 0)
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
        from .angle import Angle  # noqa: PLC0415 - required to avoid circular imports

        return Angle(radians=atan2(self.y, self.x))

    def rotate(self, angle: AngleOrDegrees) -> Vec2:
        from .angle import Angle  # noqa: PLC0415 - required to avoid circular imports

        angle = Angle(degrees=angle)
        x0, y0 = self
        sin, cos = angle.sincos()
        x = x0 * cos - y0 * sin
        y = x0 * sin + y0 * cos

        return Vec2(x, y)
