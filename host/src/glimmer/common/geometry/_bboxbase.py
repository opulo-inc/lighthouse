# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import itertools
import math
from collections.abc import Sequence
from typing import Any, ClassVar, Self, cast, overload, override

import numpy as np
import pydantic
import pydantic_core

from ._internals import create_pydantic_serializer, create_pydantic_vec_or_instance_schema
from ._vecbase import VecBase
from .string_formatting import (
    LONG_FORM,
    NO_CLASS_OPTION,
    SHORT_FORM,
    parse_composite_format_spec,
)


class BBoxBase[VecT: VecBase, VecLikeT = VecT]:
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

    @overload
    def __init__(self): ...

    @overload
    def __init__(self, start: VecT | VecLikeT, end: VecT | VecLikeT): ...

    def __init__(self, start: VecT | VecLikeT | None = None, end: VecT | VecLikeT | None = None):
        super().__init__()

        if start is None:
            start = self._vectype.zero()
        if end is None:
            end = self._vectype.zero()

        # Casting to avoid unnecessarily converting VecLike.
        start_, end_ = cast(tuple[tuple[float, ...], ...], (start, end))
        self._start, self._end = _start_end_from_points(self._vectype, (start_, end_))

    @classmethod
    def __v(cls, v: VecT | VecLikeT | tuple[float, ...]) -> VecT:
        return cls._vectype(v)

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
    def create_from_points(cls, *points: VecT | VecLikeT):
        if len(points) < 2:
            return cls.create_empty()

        if len(points) == 2:
            return cls(*points)

        # Casting to avoid unnecessarily converting VecLike.
        points_ = cast(Sequence[tuple[float, ...]], points)

        return cls(*_start_end_from_points(cls._vectype, points_))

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
        return self.__v(np.mean([[*self.start], [*self.end]], axis=0))

    @property
    def size(self) -> VecT:
        return self.end - self.start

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

    def grow(self, *dims: float) -> Self:
        """Returns a new bounding box that is larger (or smaller) than this one by the given dimensions, such that
        `bb.grow(1, 2, ...).size == bb.size + (1, 2, ...)`. The center of the box is maintained."""
        if len(dims) != self.dimensions():
            msg = f"{self.__class__.__name__}.grow() takes {self.dimensions()} arguments"
            raise TypeError(msg)

        offset_v = self.__v(dims).scale(0.5)
        start = self._start - offset_v
        end = self._end + offset_v

        return self.__class__(start, end)

    #
    # Comparison
    #

    def contains(self, other: Self | VecT | VecLikeT) -> bool:
        if isinstance(other, self.__class__):
            return self.contains_bbox(other)
        # casting because type narrowing doesn't quite work right for the isinstance check above
        other_ = cast(VecT | VecLikeT, other)
        return self.contains_point(other=other_)

    def contains_bbox(self, other: Self) -> bool:
        return self.contains_point(other.start) and self.contains_point(other.end)

    def contains_point(self, other: VecT | VecLikeT) -> bool:
        other_ = self.__v(other)

        for v, low, high in zip(other_, self._start, self._end, strict=True):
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

    def __deepcopy__(self, memo):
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

    def __contains__(self, other: VecLikeT):
        return self.contains_point(other)

    #
    # String formatting
    #

    @override
    def __format__(self, format_spec="") -> str:
        num_spec, options = parse_composite_format_spec(format_spec)
        cls = self.__class__.__name__ if NO_CLASS_OPTION not in options else ""

        format_spec = f"{num_spec}:{options}x"
        start = format(self.start, format_spec)
        end = format(self.end, format_spec)

        if LONG_FORM in options:
            return f"{cls}(start={start}, end={end})"

        if SHORT_FORM in options:
            return f"[{start} → {end}]"

        return f"{cls}({start}, {end})"

    __str__ = __format__

    @override
    def __repr__(self) -> str:
        return self.__format__(":l")

    def __rich_repr__(self):
        yield "start", tuple(self._start)
        yield "end", tuple(self._end)

    #
    # Pydantic
    #

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source: type[Any], handler: pydantic.GetCoreSchemaHandler
    ) -> pydantic_core.core_schema.CoreSchema:
        vec_schema = create_pydantic_vec_or_instance_schema(cls._vectype, cls._vectype.dimensions)

        schema = pydantic_core.core_schema.with_info_after_validator_function(
            # TODO: Avoid reconstructing bbox here.
            function=lambda v, _: cls(*v),
            schema=pydantic_core.core_schema.tuple_schema(
                [
                    vec_schema,
                    vec_schema,
                ]
            ),
            serialization=pydantic_core.core_schema.plain_serializer_function_ser_schema(
                function=cls._serialize_pydantic
            ),
        )

        return schema

    @staticmethod
    def _serialize_pydantic(value: BBoxBase[VecT]) -> tuple[tuple[float, ...], tuple[float, ...]]:
        return (tuple(value.start), tuple(value.end))

    # Workaround for https://github.com/pydantic/pydantic/issues/7779#issuecomment-1775629521
    __pydantic_serializer__: ClassVar[pydantic_core.SchemaSerializer] = create_pydantic_serializer(_serialize_pydantic)


def _start_end_from_points[VecT: VecBase](
    vec_t: type[VecT], points: Sequence[VecT] | Sequence[tuple[float, ...]]
) -> tuple[VecT, VecT]:
    points_ = np.array(points, dtype=float)

    start = np.min(points_, axis=0)
    end = np.max(points_, axis=0)

    if not np.all(np.isfinite(start)) or not np.all(np.isfinite(end)):
        return vec_t.zero(), vec_t.zero()

    return vec_t(*start), vec_t(*end)
