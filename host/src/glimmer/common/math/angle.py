# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from decimal import Decimal
from typing import Any, Self, override

import pydantic
import pydantic_core

from ._internal import PI, TAU, D, DecimalLike


class Angle:
    __slots__ = ("_radians",)

    def __init__(self, radians: DecimalLike):
        super().__init__()
        self._radians = D(radians)

    @classmethod
    def from_degrees(cls, degrees: DecimalLike) -> Self:
        degrees = Decimal(degrees)
        radians = degrees * PI / D(180)
        return cls(radians)

    @property
    def radians(self) -> Decimal:
        return self._radians

    @property
    def degrees(self) -> Decimal:
        return (self._radians / PI) * D(180)

    @property
    def turns(self) -> Decimal:
        return self._radians / TAU

    def normalized(self) -> Self:
        theta = self._radians % TAU
        if theta < 0:
            theta += TAU
        return self.__class__(theta)

    def distance(self, other: Self) -> Self:
        """Returns the smallest angle between this angle and another, such that `a + a.distance(b) == b`"""
        x = self.normalized()._radians
        y = other.normalized()._radians
        a = y - x
        dist = (a + PI) % TAU - PI

        print("a", a, "dist", dist)

        return self.__class__(dist)

    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, self.__class__):
            return NotImplemented
        return self._radians == other._radians

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, self.__class__):
            return NotImplemented
        return self._radians < other._radians

    def __le__(self, other: object) -> bool:
        if not isinstance(other, self.__class__):
            return NotImplemented
        return self < other or self == other

    def __gt__(self, other: object) -> bool:
        if not isinstance(other, self.__class__):
            return NotImplemented
        return self._radians > other._radians

    def __ge__(self, other: object) -> bool:
        if not isinstance(other, self.__class__):
            return NotImplemented
        return self > other or self == other

    def __pos__(self) -> Self:
        return self.__class__(self._radians)

    def __neg__(self) -> Self:
        return self.__class__(-self._radians)

    def __add__(self, other: Self) -> Self:
        return self.__class__(self._radians + other._radians)

    def __sub__(self, other: Self) -> Self:
        return self.__class__(self._radians - other._radians)

    @override
    def __str__(self):
        return str(self._radians)

    @override
    def __repr__(self):
        return f"{self.__class__.__name__}({self._radians!r})"

    def __rich_repr__(self):
        yield self.__class__.__name__
        yield "degrees", self.degrees

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source: type[Any], handler: pydantic.GetCoreSchemaHandler
    ) -> pydantic_core.core_schema.CoreSchema:
        return pydantic_core.core_schema.with_info_after_validator_function(
            function=lambda v, _: cls(v),
            schema=pydantic_core.core_schema.decimal_schema(),
            serialization=pydantic_core.core_schema.plain_serializer_function_ser_schema(function=lambda v: v._radians),
        )
