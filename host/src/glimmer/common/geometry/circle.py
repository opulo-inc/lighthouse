# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterator, Sequence
from typing import SupportsFloat, overload, override

import numpy as np

from glimmer.common.geometry._internals import InstancePassthroughMeta

from .matrix3 import Matrix3
from .scalar import format_scalars
from .string_formatting import (
    LONG_FORM,
    NO_CLASS_OPTION,
    SHORT_FORM,
    parse_composite_format_spec,
)
from .vec2 import Vec2, Vec2Like

type TupleXYR = tuple[float, float, float]
type CircleLike = Circle | TupleXYR | Sequence[float] | np.ndarray


class Circle(metaclass=InstancePassthroughMeta):
    __slots__ = ("_r", "_x", "_y")
    _x: float
    _y: float
    _r: float

    @overload
    def __init__(self, x: CircleLike): ...
    @overload
    def __init__(self, x: float, y: float, radius: float): ...

    def __init__(self, x: CircleLike | float, y: float | None = None, radius: float | None = None):
        super().__init__()
        match x:
            case np.ndarray():
                assert x.size >= 3, "array must have 3 elements to define a circle"
                self._x, self._y, self._r = x[:3]
            case Circle():
                # NOTE: The metaclass will always handle the Circle() case, but it's included here for completeness.
                self._x, self._y, self._r = x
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
    def xy(self) -> Vec2:
        return Vec2(self.x, self.y)

    @property
    def center(self) -> Vec2:
        return self.xy

    #
    # Introspection
    #

    def is_empty(self):
        return self.r == 0

    #
    # Comparison
    #

    def contains(self, other: CircleLike | Vec2Like) -> bool:
        if isinstance(other, Vec2) or (isinstance(other, Sequence) and len(other) == 2):
            return self.contains_point(other=other)
        return self.contains_circle(other)

    def contains_point(self, other: Vec2Like) -> bool:
        """True if this circle contains the given point."""
        dist_2 = (self.xy - Vec2(other)).squared_magnitude()
        r_2 = self.r**2
        return dist_2 <= r_2

    def contains_circle(self, other: CircleLike) -> bool:
        """True if this circle completely contains the given circle."""
        other = Circle(other)
        xy = other.xy
        r = other.r

        dist_2 = (self.xy - xy).squared_magnitude()
        r1_2 = self.r**2
        r2_2 = r**2

        return r1_2 > dist_2 + r2_2

    #
    # Operations
    #

    def transform(self, matrix: Matrix3) -> Circle:
        """Returns a copy of this circle transformed by the given matrix.

        NOTE: If the matrix is not a similarity transformation, the result of this operation is *not* valid.
        """
        x, y = matrix.map_point(self.x, self.y)
        r = matrix.map_radius(self.r)
        return self.__class__((x, y, r))

    #
    # Python object methods
    #

    def __copy__(self) -> Circle:
        # Circles are immutable, just return self.
        return self

    def __deepcopy__(self, memo):
        return self

    @override
    def __hash__(self):
        return hash((self._x, self._y, self._r))

    @override
    def __eq__(self, other: object) -> bool:
        match other:
            case Circle():
                return self._x == other._x and self._y == other._y and self._r == other._r
            case tuple() | Sequence() if len(other) == 3:
                return list(self) == list(other)
            case np.ndarray() if other.size == 3:
                return np.array_equal([self._x, self._y, self._r], other)
            case _:
                return NotImplemented

    def __len__(self) -> int:
        return 3

    def __iter__(self) -> Iterator[float]:
        yield self._x
        yield self._y
        yield self._r

    #
    # String formatting
    #

    @override
    def __format__(self, format_spec="") -> str:
        """Format as a string.

        Composite formatting options can include `d` to show diameter instead of radius.
        """
        num_spec, options = parse_composite_format_spec(format_spec)
        cls = self.__class__.__name__ if NO_CLASS_OPTION not in options else ""

        s_name, s = ("d", self.d) if "d" in options else ("r", self._r)

        x, y, s = format_scalars((self.x, self.y, s), num_spec)

        if LONG_FORM in options:
            s_name = "radius" if s_name == "r" else "diameter"
            return f"{cls}(x={x}, y={y}, {s_name}={s})"

        if SHORT_FORM in options:
            s_name = "⌀" if s_name == "d" else "r"
            return f"({x}, {y}, {s_name}{s})"

        return f"{cls}({x}, {y}, {s_name}={s})"

    __str__ = __format__

    @override
    def __repr__(self) -> str:
        return self.__format__(":l")

    def __rich_repr__(self):
        yield "x", self._x
        yield "y", self._y
        yield "radius", self._r
