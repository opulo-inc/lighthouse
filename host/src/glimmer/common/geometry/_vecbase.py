# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence
from math import isclose, sqrt
from typing import Any, ClassVar, Self, SupportsFloat, override

import pydantic
import pydantic_core

from ._internals import (
    InstancePassthroughMeta,
    create_pydantic_serializer,
    create_pydantic_vec_or_instance_schema,
)
from .scalar import format_scalars
from .string_formatting import NO_CLASS_OPTION, SHORT_FORM, parse_composite_format_spec


class VecBase(metaclass=InstancePassthroughMeta):
    __slots__ = ("_elements",)
    _elements: tuple[float, ...]
    dimensions: int = 0

    def __init_subclass__(cls, dimensions, **kwargs) -> None:
        super().__init_subclass__(**kwargs)
        cls.dimensions = dimensions

    def __init__(self, *elements: SupportsFloat):
        super().__init__()
        # NOTE: Always initialize _elements before raising exceptions to prevent errors if __repr__/__str__
        # is called while printing the backtrace.
        self._elements = (0,) * self.dimensions

        if len(elements) != self.dimensions:
            msg = f"{self.__class__.__name__} expects {self.dimensions} values"
            raise ValueError(msg)

        self._elements = tuple(float(v) for v in elements)

    @classmethod
    def zero(cls):
        return cls(*[0] * cls.dimensions)

    #
    # Properties
    #

    def magnitude(self) -> float:
        return sqrt(self.squared_magnitude())

    def squared_magnitude(self) -> float:
        return sum(e**2 for e in self._elements)

    #
    # Operations
    #

    def normalize(self) -> Self:
        els = self._elements
        if all(e == 0 for e in els):
            result = (0 for _ in els)
        else:
            m = self.magnitude()
            result = (e / m for e in els)

        return self.__class__(*result)

    def scale(self, other: Iterable[float] | float) -> Self:
        if isinstance(other, Iterable):
            result = (an * bn for an, bn in zip(self, other, strict=True))
        else:
            result = (a * other for a in self)
        return self.__class__(*result)

    #
    # Comparison
    #

    def is_close(self, other: Iterable[float], rel: float = 1e-09, abs: float = 1e-9) -> bool:
        return all(isclose(an, bn, rel_tol=rel, abs_tol=abs) for an, bn in zip(self, other, strict=False))

    #
    # Python object methods
    #

    def __copy__(self) -> Self:
        # Vectors are immutable, just return self.
        return self

    def __deepcopy__(self, memo):
        return self

    @override
    def __hash__(self):
        return hash(self._elements)

    @override
    def __eq__(self, other: object) -> bool:
        match other:
            case VecBase():
                return self._elements == other._elements
            case Sequence():
                return self._elements == other
            case _:
                return NotImplemented

    def __pos__(self) -> Self:
        return self.__class__(*self._elements)

    def __neg__(self) -> Self:
        return self.__class__(*(-e for e in self._elements))

    def __add__(self, other: Iterable[float]) -> Self:
        # This is faster than the equivalent generator expression:
        # result = (an + bn for an, bn in zip_longest(self._elements, other, fillvalue=0))
        result = list(self._elements)
        maxi = self.dimensions - 1

        for i, bn in enumerate(other):
            result[i] += bn
            if i == maxi:
                break

        return self.__class__(*result)

    def __sub__(self, other: Iterable[float]) -> Self:
        result = list(self._elements)
        maxi = self.dimensions - 1

        for i, bn in enumerate(other):
            result[i] -= bn
            if i == maxi:
                break

        return self.__class__(*result)

    def __getitem__(self, index: int) -> float:
        return self._elements[index]

    def __len__(self) -> int:
        return len(self._elements)

    def __iter__(self) -> Iterator[float]:
        yield from self._elements

    #
    # String formatting
    #

    @override
    def __format__(self, format_spec="") -> str:
        num_spec, options = parse_composite_format_spec(format_spec)
        cls = self.__class__.__name__ if NO_CLASS_OPTION not in options else ""

        v = format_scalars(self, num_spec)
        vf = ", ".join(v)

        if SHORT_FORM in options:
            return f"({vf})"

        return f"{cls}({vf})"

    __str__ = __format__

    @override
    def __repr__(self) -> str:
        return self.__format__(":l")

    #
    # Pydantic
    #

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source: type[Any], handler: pydantic.GetCoreSchemaHandler
    ) -> pydantic_core.core_schema.CoreSchema:
        py_schema = create_pydantic_vec_or_instance_schema(cls, cls.dimensions)

        schema = pydantic_core.core_schema.with_info_after_validator_function(
            function=lambda v, _: cls(v),
            schema=py_schema,
            serialization=pydantic_core.core_schema.plain_serializer_function_ser_schema(
                function=cls._serialize_pydantic
            ),
        )

        return schema

    @staticmethod
    def _serialize_pydantic(value: VecBase) -> tuple[float, ...]:
        return tuple(value)

    # Workaround for https://github.com/pydantic/pydantic/issues/7779#issuecomment-1775629521
    __pydantic_serializer__: ClassVar[pydantic_core.SchemaSerializer] = create_pydantic_serializer(_serialize_pydantic)
