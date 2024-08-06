# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from decimal import Decimal
from math import atan2
from typing import Any, Self, override

import pydantic
import pydantic_core

from ._internal import D, DecimalLike
from .angle import Angle


class Vec2D:
    __slots__ = ("_x", "_y")
    _x: Decimal
    _y: Decimal

    def __init__(self, x: DecimalLike, y: DecimalLike):
        super().__init__()
        self._x = D(x)
        self._y = D(y)

    @property
    def x(self) -> Decimal:
        return self._x

    @property
    def y(self) -> Decimal:
        return self._y

    def magnitude(self) -> Decimal:
        return Decimal.sqrt(self.squared_magnitude())

    def squared_magnitude(self) -> Decimal:
        return self.x**2 + self.y**2

    def normal(self) -> Self:
        return self.__class__(-self.y, self.x)

    def angle(self) -> Angle:
        return Angle(atan2(self.y, self.x))

    def normalized(self) -> Self:
        if self.x.is_zero() and self.y.is_zero():
            return self.__class__(0, 0)

        m = self.magnitude()
        x = self.x / m
        y = self.y / m
        return self.__class__(x, y)

    def scale(self, other: Self) -> Self:
        return self.__class__(self._x * other._x, self._y * other._y)

    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, self.__class__):
            return NotImplemented
        return self._x == other._x and self._y == other._y

    def __pos__(self) -> Self:
        return self.__class__(self._x, self._y)

    def __neg__(self) -> Self:
        return self.__class__(-self._x, -self._y)

    def __add__(self, other: Self) -> Self:
        return self.__class__(self._x + other._x, self._y + other._y)

    def __sub__(self, other: Self) -> Self:
        return self.__class__(self._x - other._x, self._y - other._y)

    def __len__(self) -> int:
        return 2

    def __getitem__(self, index: int) -> Decimal:
        return (self._x, self._y)[index]

    def __iter__(self):
        return iter((self._x, self._y))

    @override
    def __str__(self):
        return f"({self.x}, {self.y})"

    @override
    def __repr__(self):
        return f"{self.__class__.__name__}({self.x!r}, {self.y!r})"

    def __rich_repr__(self):
        yield self.__class__.__name__
        yield self.x
        yield self.y

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source: type[Any], handler: pydantic.GetCoreSchemaHandler
    ) -> pydantic_core.core_schema.CoreSchema:
        return pydantic_core.core_schema.with_info_after_validator_function(
            function=lambda v, _: cls(*v),
            schema=pydantic_core.core_schema.tuple_schema(
                [pydantic_core.core_schema.decimal_schema(), pydantic_core.core_schema.decimal_schema()]
            ),
            serialization=pydantic_core.core_schema.plain_serializer_function_ser_schema(function=lambda v: (v.x, v.y)),
        )
