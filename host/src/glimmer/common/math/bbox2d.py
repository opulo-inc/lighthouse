# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from decimal import Decimal
from typing import Any, Self, override

import pydantic
import pydantic_core

from ._internal import NEG_INF, POS_INF, D, DecimalLike
from .vec2d import Vec2D


class BBox2D:
    __slots__ = ("_x", "_y", "_w", "_h")

    def __init__(self, x: DecimalLike, y: DecimalLike, w: DecimalLike, h: DecimalLike):
        super().__init__()
        self._x = D(x)
        self._y = D(y)
        self._w = D(w)
        self._h = D(h)

    @classmethod
    def from_corners(cls, x1: DecimalLike, y1: DecimalLike, x2: DecimalLike, y2: DecimalLike):
        x1 = D(x1)
        y1 = D(y1)
        x2 = D(x2)
        y2 = D(y2)

        if x2 < x1:
            x1, x2 = x2, x1

        if y2 < y1:
            y1, y2 = y2, y1

        return cls(x1, y1, x2 - x1, y2 - y1)

    @classmethod
    def from_points(cls, *points: Vec2D):
        x1 = y1 = POS_INF
        x2 = y2 = NEG_INF

        for p in points:
            x1 = min(x1, p.x)
            y1 = min(y1, p.y)
            x2 = max(x2, p.x)
            y2 = max(y2, p.y)

        if any(v.is_infinite() for v in (x1, y1, x2, y2)):
            return cls(0, 0, 0, 0)

        return cls.from_corners(x1, y1, x2, y2)

    @classmethod
    def combine(cls, *boxes: Self):
        x1 = y1 = POS_INF
        x2 = y2 = NEG_INF

        for b in boxes:
            if not b.is_valid():
                continue

            print(b, b.x1, b.y1, b.x2, b.y2)

            x1 = min(x1, b.x1)
            y1 = min(y1, b.y1)
            x2 = max(x2, b.x2)
            y2 = max(y2, b.y2)

        if any(v.is_infinite() for v in (x1, y1, x2, y2)):
            return cls(0, 0, 0, 0)

        print("out", x1, y1, x2, y2)
        return cls.from_corners(x1, y1, x2, y2)

    @property
    def x(self) -> Decimal:
        return self._x

    @property
    def y(self) -> Decimal:
        return self._y

    @property
    def w(self) -> Decimal:
        return self._w

    @property
    def h(self) -> Decimal:
        return self._h

    @property
    def x1(self) -> Decimal:
        return self._x

    @property
    def y1(self) -> Decimal:
        return self._y

    @property
    def x2(self) -> Decimal:
        return self._x + self._w

    @property
    def y2(self) -> Decimal:
        return self._y + self._h

    @property
    def start(self) -> Vec2D:
        return Vec2D(self.x1, self.y1)

    @property
    def end(self) -> Vec2D:
        return Vec2D(self.x2, self.y2)

    @property
    def top_left(self) -> Vec2D:
        return Vec2D(self.x1, self.y2)

    @property
    def top_right(self) -> Vec2D:
        return Vec2D(self.x2, self.y2)

    @property
    def bottom_right(self) -> Vec2D:
        return Vec2D(self.x2, self.y1)

    @property
    def bottom_left(self) -> Vec2D:
        return Vec2D(self.x, self.y1)

    @property
    def center(self) -> Vec2D:
        return Vec2D(self.x1 + self.w / 2, self.x1 + self.h / 2)

    def is_valid(self):
        return not self._w.is_zero() and not self._h.is_zero()

    def grow(self, dx: DecimalLike, dy: DecimalLike | None = None) -> Self:
        if dy is None:
            dy = dx

        dx = D(dx)
        dy = D(dy)

        return self.__class__.from_corners(self.x1 - dx, self.y1 - dy, self.x2 + dx, self.y2 + dy)

    def contains(self, other: Self | Vec2D) -> bool:
        if isinstance(other, Vec2D):
            return self.contains_point(other)
        return self.contains_bbox(other)

    def contains_bbox(self, other: Self) -> bool:
        return self.contains_point(other.start) and self.contains_point(other.end)

    def contains_point(self, other: Vec2D) -> bool:
        return other.x >= self.x1 and other.x <= self.x2 and other.y >= self.y and other.y <= self.y2

    def constrain_point(self, other: Vec2D) -> Vec2D:
        x = min(max(other.x, self.x1), self.x2)
        y = min(max(other.y, self.y1), self.y2)
        return Vec2D(x, y)

    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, self.__class__):
            return NotImplemented
        return self._x == other._x and self._y == other._y and self._w == other._w and self._h == other._h

    def __add__(self, other: Self) -> Self:
        return self.combine(self, other)

    def __len__(self) -> int:
        return 4

    def __getitem__(self, index: int) -> Decimal:
        return (self._x, self._y, self._w, self._h)[index]

    def __iter__(self):
        return iter((self._x, self._y, self._w, self._h))

    def __contains__(self, other: Vec2D):
        return self.contains_point(other)

    @override
    def __str__(self):
        return f"(({self.x}, {self.y}), ({self.w}, {self.h}))"

    @override
    def __repr__(self):
        return f"{self.__class__.__name__}({self.x!r}, {self.y!r}, {self.w!r}, {self.h!r})"

    def __rich_repr__(self):
        yield self.__class__.__name__
        yield "x", self.x
        yield "y", self.y
        yield "w", self.w
        yield "h", self.h

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source: type[Any], handler: pydantic.GetCoreSchemaHandler
    ) -> pydantic_core.core_schema.CoreSchema:
        return pydantic_core.core_schema.with_info_after_validator_function(
            function=lambda v, _: cls(*v),
            schema=pydantic_core.core_schema.tuple_schema(
                [
                    pydantic_core.core_schema.decimal_schema(),
                    pydantic_core.core_schema.decimal_schema(),
                    pydantic_core.core_schema.decimal_schema(),
                    pydantic_core.core_schema.decimal_schema(),
                ]
            ),
            serialization=pydantic_core.core_schema.plain_serializer_function_ser_schema(
                function=lambda v: (v.x, v.y, v.w, v.h)
            ),
        )
