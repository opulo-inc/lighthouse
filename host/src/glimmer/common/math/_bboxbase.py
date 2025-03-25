# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import itertools
import math
from collections.abc import Sequence
from typing import Any, ClassVar, Self, override

import numpy as np
import pydantic
import pydantic_core

from glimmer.common.rich import rich_repr_as_repr

from ._vecbase import VecBase


class BBoxBase[VecT: VecBase]:
    __slots__ = (
        "_end",
        "_start",
    )
    _vectype: ClassVar[type]
    _start: VecT
    _end: VecT

    def __init_subclass__(cls, vectype: type[VecT], **kwargs) -> None:
        super().__init_subclass__(**kwargs)
        cls._vectype = vectype

    def __init__(self, start: VecT, end: VecT):
        super().__init__()
        self._start, self._end = _start_end_from_points(self._vectype, (start, end))

    @classmethod
    def __v(cls, *elements: float) -> VecT:
        return cls._vectype(*elements)

    @classmethod
    def dimensions(cls):
        return cls._vectype.dimensions

    #
    # Creation
    #

    @classmethod
    def create_empty(cls):
        return cls(cls._vectype.zero(), cls._vectype.zero())

    @classmethod
    def create_from_points(cls, *points: VecT):
        if len(points) < 2:
            return cls.create_empty()

        if len(points) == 2:
            return cls(*points)

        return cls(*_start_end_from_points(cls._vectype, points))

    @classmethod
    def create_combined(cls, *boxes: Self):
        points = list(itertools.chain(*((b.start, b.end) for b in boxes)))
        return cls.create_from_points(*points)

    #
    # Properties
    #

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
    def size(self) -> VecT:
        return self.start - self.end

    @property
    def area(self) -> float:
        return math.prod(self.size)

    #
    # Introspection
    #

    def is_empty(self):
        return self.area == 0

    #
    # Operations
    #

    def grow(self, *offsets: float) -> Self:
        if len(offsets) != self.dimensions():
            msg = f"{self.__class__.__name__}.grow() takes {self.dimensions()} arguments"
            raise TypeError(msg)

        start = self._start - self.__v(*offsets)
        end = self._end + self.__v(*offsets)

        return self.__class__(start, end)

    #
    # Comparison
    #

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

    #
    # Constraining
    #

    def constrain_point[PointT: VecBase](self, other: PointT) -> PointT:
        elements = (self.constrain_scalar(d, x) for d, x in enumerate(other))
        return other.__class__(*elements)

    def constrain_scalar(self, dim: int, value: float):
        low = self._start[dim]
        high = self._end[dim]
        return min(max(value, low), high)

    #
    # Python object methods
    #

    def __copy__(self) -> Self:
        # BBox is immutable, just return self.
        return self

    @override
    def __hash__(self):
        return hash((self.start, self.end))

    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, self.__class__):
            return NotImplemented
        return self._start == other._start and self._end == other._end

    def __add__(self, other: Self) -> Self:
        return self.create_combined(self, other)

    def __len__(self) -> int:
        return 2

    def __getitem__(self, index: int) -> VecT:
        return (self._start, self._end)[index]

    def __iter__(self):
        return iter((self._start, self._end))

    def __contains__(self, other: VecT):
        return self.contains_point(other)

    def __rich_repr__(self):
        yield "start", tuple(self._start)
        yield "end", tuple(self._end)

    __repr__ = rich_repr_as_repr

    @override
    def __format__(self, format_spec="") -> str:
        return f"{self.__class__.__name__} @ {format(self.start, format_spec)} -> {format(self.end, format_spec)}"

    __str__ = __format__

    #
    # Pydantic
    #

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source: type[Any], handler: pydantic.GetCoreSchemaHandler
    ) -> pydantic_core.core_schema.CoreSchema:
        vec_schema = pydantic_core.core_schema.tuple_schema(
            [pydantic_core.core_schema.float_schema()] * cls.dimensions()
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


def _start_end_from_points[VecT: VecBase](vec_t: type[VecT], points: Sequence[VecT]) -> tuple[VecT, VecT]:
    points_ = np.array(points, dtype=float)

    start = np.min(points_, axis=0)
    end = np.max(points_, axis=0)

    if not np.all(np.isfinite(start)) or not np.all(np.isfinite(end)):
        return vec_t.zero(), vec_t.zero()

    return vec_t(*start), vec_t(*end)
