# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence
from decimal import Decimal
from itertools import zip_longest
from typing import Any, Self, get_args, override

import pydantic
import pydantic_core

from glimmer.common.typing import IntrospectGenericBases

from ._internal import D, DecimalLike


class VecBase[N](IntrospectGenericBases):
    __slots__ = ("_elements",)
    _elements: Sequence[Decimal]

    def __init__(self, *elements: DecimalLike):
        super().__init__()

        if len(elements) != self.dimensions():
            msg = f"{self.__class__.__name__} takes {self.dimensions()} arguments"
            raise TypeError(msg)

        self._elements = tuple(D(e) for e in elements)

    @classmethod
    def dimensions(cls) -> int:
        literal = cls.__generic_bases__[VecBase][0]
        return get_args(literal)[0]

    @classmethod
    def zero(cls):
        return cls(*[0] * cls.dimensions())

    def magnitude(self) -> Decimal:
        return self.squared_magnitude().sqrt()

    def squared_magnitude(self) -> Decimal:
        return D(sum(e**2 for e in self))

    def normalized(self) -> Self:
        if all(e.is_zero() for e in self):
            result = (D(0) for _ in self)
        else:
            m = self.magnitude()
            result = (e / m for e in self)

        return self.__class__(*result)

    def scale(self, other: Self) -> Self:
        result = (an * bn for an, bn in zip(self, other, strict=True))
        return self.__class__(*result)

    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, self.__class__):
            return NotImplemented

        return self._elements == other._elements

    def __lt__(self, other: Self) -> bool:
        return tuple(self) < tuple(other._elements)

    def __gt__(self, other: Self) -> bool:
        return tuple(self) > tuple(other._elements)

    def __pos__(self) -> Self:
        return self.__class__(*self)

    def __neg__(self) -> Self:
        return self.__class__(*(-e for e in self))

    def __add__(self, other: Iterable[DecimalLike]) -> Self:
        result = (an + D(bn) for an, bn in zip_longest(self, other, fillvalue=0))
        return self.__class__(*result)

    def __sub__(self, other: Iterable[DecimalLike]) -> Self:
        result = (an - D(bn) for an, bn in zip_longest(self, other, fillvalue=0))
        return self.__class__(*result)

    @override
    def __str__(self):
        els = (f"{e}" for e in self)
        return f"({", ".join(els)})"

    @override
    def __repr__(self):
        els = (str(e) for e in self)
        return f"{self.__class__.__name__}({", ".join(els)})"

    def __rich_repr__(self):
        yield self.__class__.__name__
        yield from (str(e) for e in self)

    def __getitem__(self, index: int) -> Decimal:
        return self._elements[index]

    def __len__(self) -> int:
        return len(self._elements)

    def __iter__(self) -> Iterator[Decimal]:
        yield from self._elements

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source: type[Any], handler: pydantic.GetCoreSchemaHandler
    ) -> pydantic_core.core_schema.CoreSchema:
        py_schema = pydantic_core.core_schema.tuple_schema(
            items_schema=[pydantic_core.core_schema.decimal_schema()] * cls.dimensions()
        )

        schema = pydantic_core.core_schema.with_info_after_validator_function(
            function=lambda v, _: cls(*v),
            schema=py_schema,
            serialization=pydantic_core.core_schema.plain_serializer_function_ser_schema(function=lambda v: tuple(v)),
        )

        # Workaround for https://github.com/pydantic/pydantic/issues/7779#issuecomment-1775629521
        cls.__pydantic_serializer__ = pydantic_core.SchemaSerializer(schema)

        return schema
