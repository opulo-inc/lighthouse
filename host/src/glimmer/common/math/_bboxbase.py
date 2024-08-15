# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import itertools
from decimal import Decimal
from functools import reduce
from typing import Any, Self, override

import pydantic
import pydantic_core

from glimmer.common.typing import IntrospectGenericBases

from ._internal import NEG_INF, POS_INF, D, DecimalLike
from ._vecbase import VecBase


class BBoxBase[VecT: VecBase](IntrospectGenericBases):
    __slots__ = ("_start", "_end")
    _start: VecT
    _end: VecT

    def __init__(self, start: VecT, end: VecT):
        super().__init__()
        self._start, self._end = _start_end_from_points(self.__V(), start, end)

    @classmethod
    def __V(cls) -> type[VecT]:  # noqa: N802
        return cls.__generic_bases__[BBoxBase][0]

    @classmethod
    def __v(cls, *elements: Decimal) -> VecT:
        return cls.__V()(*elements)

    @classmethod
    def dimensions(cls):
        return cls.__V().dimensions()

    @classmethod
    def empty(cls):
        return cls(cls.__V().zero(), cls.__V().zero())

    @classmethod
    def from_points(cls, *points: VecT):
        if len(points) < 2:
            return cls.empty()

        if len(points) == 2:
            return cls(*points)

        return cls(*_start_end_from_points(cls.__V(), *points))

    @classmethod
    def combine(cls, *boxes: Self):
        points = list(itertools.chain(*((b.start, b.end) for b in boxes)))
        return cls.from_points(*points)

    @property
    def start(self) -> VecT:
        return self._start

    @property
    def end(self) -> VecT:
        return self._end

    @property
    def center(self) -> VecT:
        center = []
        for d in range(self.dimensions()):
            center.append((self.start[d] + self.end[d]) / 2)
        return self.__v(*center)

    @property
    def area(self) -> Decimal:
        span = self.end - self.start
        return reduce(lambda a, b: a * b, span)

    def is_valid(self):
        return self.area != 0

    def grow(self, *offsets: DecimalLike) -> Self:
        if len(offsets) != self.dimensions():
            msg = f"{self.__class__.__name__}.grow takes {self.dimensions()} arguments"
            raise TypeError(msg)

        start = list(self._start)
        end = list(self._end)

        for d, offset in enumerate(offsets):
            delta = D(offset)
            start[d] -= delta
            end[d] += delta

        return self.__class__(self.__v(*start), self.__v(*end))

    def contains(self, other: Self | VecT) -> bool:
        if isinstance(other, VecBase):
            return self.contains_point(other=other)
        return self.contains_bbox(other)

    def contains_bbox(self, other: Self) -> bool:
        return self.contains_point(other.start) and self.contains_point(other.end)

    def contains_point(self, other: VecT) -> bool:
        for v, low, high in zip(other, self._start, self._end, strict=True):
            if v < low:
                return False
            if v > high:
                return False
        return True

    def constrain_point[PointT: VecBase](self, other: PointT) -> PointT:
        result = []

        for v, low, high in zip(other, self._start, self._end, strict=False):
            result.append(min(max(v, low), high))

        return other.__class__(*result)

    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, self.__class__):
            return NotImplemented
        return self._start == other._start and self._end == other._end

    def __add__(self, other: Self) -> Self:
        return self.combine(self, other)

    def __len__(self) -> int:
        return 2

    def __getitem__(self, index: int) -> VecT:
        return (self._start, self._end)[index]

    def __iter__(self):
        return iter((self._start, self._end))

    def __contains__(self, other: VecT):
        return self.contains_point(other)

    @override
    def __str__(self):
        return f"({self._start} -> {self._end})"

    @override
    def __repr__(self):
        return f"({self._start!r} -> {self._end!r})"

    def __rich_repr__(self):
        yield self.__class__.__name__
        yield "start", self._start
        yield "end", self._end

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source: type[Any], handler: pydantic.GetCoreSchemaHandler
    ) -> pydantic_core.core_schema.CoreSchema:
        vec_schema = pydantic_core.core_schema.tuple_schema(
            [pydantic_core.core_schema.decimal_schema()] * cls.dimensions()
        )

        schema = pydantic_core.core_schema.with_info_after_validator_function(
            function=lambda v, _: cls(*v),
            schema=pydantic_core.core_schema.tuple_schema(
                [
                    vec_schema,
                    vec_schema,
                ]
            ),
            serialization=pydantic_core.core_schema.plain_serializer_function_ser_schema(
                function=lambda v: (tuple(v.start), tuple(v.end))
            ),
        )

        # Workaround for https://github.com/pydantic/pydantic/issues/7779#issuecomment-1775629521
        cls.__pydantic_serializer__ = pydantic_core.SchemaSerializer(schema)

        return schema


def _start_end_from_points[VecT](vec_t, *points: VecBase) -> tuple[VecT, VecT]:
    dims = vec_t.dimensions()
    start: list[Decimal] = [POS_INF] * dims
    end: list[Decimal] = [NEG_INF] * dims

    for p in points:
        for d in range(dims):
            start[d] = min(start[d], p[d])
            end[d] = max(end[d], p[d])

    if any(v.is_infinite() for v in (*start, *end)):
        return vec_t.zero(), vec_t.zero()

    return vec_t(*start), vec_t(*end)
