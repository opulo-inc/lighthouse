# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterator, Sequence
from typing import Self, SupportsFloat, overload, override

import numpy as np

from glimmer.common.rich import rich_repr_as_repr

from .matrix3 import Matrix3
from .vec2d import Vec2D, Vec2DLike

type TupleXYR = tuple[float, float, float]
type _CircleLike = TupleXYR | Sequence[float] | np.ndarray


class Circle:
    __slots__ = ("_r", "_x", "_y")
    _x: float
    _y: float
    _r: float

    @overload
    def __init__(self, x: _CircleLike): ...
    @overload
    def __init__(self, x: float, y: float, radius: float): ...

    def __init__(self, x: _CircleLike | float, y: float | None = None, radius: float | None = None):
        super().__init__()
        match x:
            case np.ndarray():
                assert x.size >= 3, "array must have 3 elements to define a circle"
                self._x, self._y, self._r = x[:3]
            case tuple() | Sequence():
                assert len(x) >= 3, "sequence must have 3 elements to define a circle"
                self._x, self._y, self._r = x[:3]
            case float() | SupportsFloat():
                assert y is not None, "y is required"
                assert radius is not None, "radius is required"
                self._x, self._y, self._r = x, y, radius

    #
    # Properties
    #

    @property
    def x(self) -> float:
        return self._x

    @property
    def y(self) -> float:
        return self._y

    @property
    def r(self) -> float:
        return self._r

    @property
    def radius(self) -> float:
        return self.r

    @property
    def d(self) -> float:
        return self.r * 2

    @property
    def diameter(self) -> float:
        return self.d

    @property
    def xy(self) -> Vec2D:
        return Vec2D(self.x, self.y)

    @property
    def center(self) -> Vec2D:
        return self.xy

    #
    # Introspection
    #

    def is_empty(self):
        return self.r == 0

    #
    # Comparison
    #

    def contains(self, other: Self | Vec2D) -> bool:
        if isinstance(other, Vec2D):
            return self.contains_point(other=other)
        return self.contains_circle(other)

    def contains_point(self, other: Vec2D | Vec2DLike) -> bool:
        """True if this circle contains the given point."""
        dist_2 = (self.xy - Vec2D.create(other)).squared_magnitude()
        r_2 = self.r**2
        return dist_2 <= r_2

    def contains_circle(self, other: Circle) -> bool:
        """True if this circle completely contains the given circle."""
        dist_2 = (self.xy - other.xy).squared_magnitude()
        r1_2 = self.r**2
        r2_2 = other.r**2

        return r1_2 > dist_2 + r2_2

    #
    # Operations
    #

    def transform(self, matrix: Matrix3):
        """Returns a copy of this circle transformed by the given matrix.

        NOTE: If the matrix is not a similarity transformation, the result of this operation is *not* valid.
        """
        x, y = matrix.map_point(self.x, self.y)
        r = matrix.map_radius(self.r)
        return self.__class__((x, y, r))

    #
    # Python object methods
    #

    def __copy__(self) -> Self:
        # Circles are immutable, just return self.
        return self

    @override
    def __hash__(self):
        return hash((self._x, self._y, self._r))

    @override
    def __eq__(self, other: object) -> bool:
        match other:
            case Circle():
                return self._x == other._x and self._y == other._y and self._r == other._r
            case tuple() | Sequence() | np.ndarray():
                return np.array_equal([self._x, self._y, self._r], other)
            case _:
                return NotImplemented

    def __rich_repr__(self):
        yield "x", self._x
        yield "y", self._y
        yield "radius", self._r

    __repr__ = rich_repr_as_repr

    @override
    def __format__(self, format_spec="") -> str:
        """Format using `f"{c:0.2f:...}"` where `...` can include `d` to show diameter instead of radius and `s` to
        show in short form."""
        format_spec, _, options = format_spec.partition(":")

        vl, v = ("r", self._r) if "d" not in options else ("d", self.d)

        x, y, v = (format(el, format_spec) for el in (self._x, self._y, v))

        if "s" not in options:
            return f"Circle({x}, {y}, {vl}={v})"

        if vl == "d":
            v = f"⌀{v}"
        else:
            v = f"{v}r"

        return f"({x}, {y}, {v})"

    __str__ = __format__

    def __len__(self) -> int:
        return 3

    def __iter__(self) -> Iterator[float]:
        yield self._x
        yield self._y
        yield self._r
