# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Literal, override

import numpy as np
import pydantic
import pydantic_core

from glimmer.common.pydantic_ext import custom_type_as_dict_schema

from . import _opencv, _shapely
from .angle import Angle, AngleOrDegrees
from .bbox2 import BBox2
from .matrix3 import Matrix3
from .scalar import format_scalars
from .string_formatting import (
    LONG_FORM,
    NO_CLASS_OPTION,
    SHORT_FORM,
    parse_composite_format_spec,
)
from .vec2 import Vec2, Vec2Like


class OBBox2:
    """An oriented 2-dimensional bounding box."""

    __slots__ = ("_center", "_rotation", "_size")

    _center: Vec2
    _size: Vec2
    _rotation: Angle

    def __init__(self, center: Vec2Like, size: Vec2Like, rotation: AngleOrDegrees):
        super().__init__()
        self._center = Vec2(center)
        self._size = Vec2(size)
        self._rotation = Angle(degrees=rotation)

    #
    # Creation methods
    #

    @classmethod
    def create_empty(cls) -> OBBox2:
        """Creates an empty OBB"""
        return cls((0, 0), (0, 0), 0)

    @classmethod
    def create_from_bbox2(cls, bb: BBox2):
        return cls(bb.center, bb.size, 0)

    @classmethod
    def create_from_points(
        cls,
        points: Sequence[Vec2Like] | np.ndarray,
        _implementation: Literal["shapely", "opencv"] = "shapely",
    ) -> OBBox2:
        """Creates a minimum, oriented bounding box that envelopes the given points.

        If there are less than 3 points provided or if the points do not have a valid envelope, an empty OBB is
        returned.

        NOTE: This currently uses Shapely's `oriented_envelope` over OpenCV's `minAreaRect`, since Shapely's works
              across data types.
        """
        points = np.array(points, dtype=float)

        match _implementation:
            case "shapely":
                corners = _shapely.minimum_oriented_envelope(points)
                if corners is None:
                    return cls.create_empty()

                return cls.create_from_corners(*corners)
            case "opencv":
                rect = _opencv.minimum_oriented_envelope(points)
                if rect is None:
                    return cls.create_empty()
                center, size, angle = rect
                return cls(center, size, Angle(degrees=angle))

    @classmethod
    def create_from_corners(cls, p0: Vec2Like, p1: Vec2Like, p2: Vec2Like, p3: Vec2Like) -> OBBox2:
        """Creates an OBB given four oriented corners.

        NOTE: This assumes the corners form a valid oriented rectangle but does not check this constraint, as such,
              invalid corners will yield nonsensical results.
        """
        p0, p1, p2, p3 = (Vec2(p) for p in (p0, p1, p2, p3))

        center = Vec2((p0.x + p2.x) / 2, (p0.y + p2.y) / 2)
        e01 = p0 - p1
        e12 = p1 - p2
        size = (e12.magnitude(), e01.magnitude())
        c0 = p0 - center
        c1 = p1 - center
        angle = (c0 + c1).angle()

        return cls(center, size, angle)

    def replace(
        self,
        center: Vec2Like | None = None,
        size: Vec2Like | None = None,
        rotation: Angle | None = None,
    ) -> OBBox2:
        return OBBox2(
            center=center if center is not None else self.center,
            size=size if size is not None else self.size,
            rotation=rotation if rotation is not None else self.rotation,
        )

    #
    # Properties
    #

    @property
    def center(self) -> Vec2:
        return self._center

    @property
    def size(self) -> Vec2:
        return self._size

    @property
    def rotation(self) -> Angle:
        return self._rotation

    @property
    def width(self) -> float:
        return self._size.x

    @property
    def height(self) -> float:
        return self._size.y

    @property
    def area(self) -> float:
        return self.width * self.height

    @property
    def top_left(self) -> Vec2:
        """The top-left corner of the OBB. Note that "top-left" is designated before rotation, so this point isn't
        necessarily the top-leftmost point."""
        return self.center + Vec2(-self.width / 2, -self.height / 2).rotate(self._rotation)

    @property
    def top_right(self) -> Vec2:
        return self.center + Vec2(self.width / 2, -self.height / 2).rotate(self._rotation)

    @property
    def bottom_right(self) -> Vec2:
        return self.center + Vec2(self.width / 2, self.height / 2).rotate(self._rotation)

    @property
    def bottom_left(self) -> Vec2:
        return self.center + Vec2(-self.width / 2, self.height / 2).rotate(self._rotation)

    @property
    def corners(self) -> tuple[Vec2, Vec2, Vec2, Vec2]:
        return (self.top_left, self.top_right, self.bottom_right, self.bottom_left)

    @property
    def bbox2(self) -> BBox2:
        return BBox2.create_from_points(*self.corners)

    @property
    def enclosing_circle(self) -> tuple[float, float, float]:
        x, y = self.center
        radius = self.size.magnitude() / 2
        return x, y, radius

    #
    # Introspection
    #

    def is_empty(self):
        return self.area == 0

    #
    # Operations
    #

    def swap_dimensions(self) -> OBBox2:
        """Returns an equivalent OBB but with width and height swapped. Rotation is normalized."""
        width, height = self.height, self.width

        rotation = (self.rotation + Angle(degrees=90)).normalize_90()

        return OBBox2(self.center, (width, height), rotation)

    def rotate(self, rotation: Angle) -> OBBox2:
        return self.replace(rotation=self.rotation + rotation)

    def translate(self, offset: Vec2Like) -> OBBox2:
        return self.replace(center=self.center + Vec2(offset))

    def transform(self, matrix: Matrix3) -> OBBox2:
        """Applies the given transformation matrix and returns a new OBB.

        NOTE: This will produce unexpected results for non-similar transformations - perspective, skew, non-uniform
        scale, etc.
        """

        # NOTE: This implementation does additional work to preserve the angle "handedness", especially useful when
        # transforming between image and camera space and visualizing results. It's possible do this faster/in less
        # code by just transforming the corners and then creating a new OBB from the transformed corners.
        center = matrix.map_point(self.center)
        c0, c1, c2, _ = matrix.map_points(self.corners)

        e01 = c0 - c1
        e12 = c1 - c2
        size = (e01.magnitude(), e12.magnitude())

        direction = matrix.map_point(self.center + self.rotation.direction()) - center
        rotation = direction.angle()

        return OBBox2(center=center, size=size, rotation=rotation)

    def normalize(self) -> OBBox2:
        obb = self
        if obb.width < obb.height:
            obb = obb.swap_dimensions()

        rot = obb.rotation.normalize_90()

        return obb.replace(rotation=rot)

    def normalize_45(self) -> OBBox2:
        obb = self.normalize()
        rot = obb.rotation.degrees
        if rot > 45 or rot < -45:
            return obb.swap_dimensions()
        return obb

    def grow(self, x: float, y: float) -> OBBox2:
        return self.replace(size=self.size + Vec2(x, y))

    #
    # Comparison
    #

    def is_equivalent(self, other: OBBox2) -> bool:
        """Checks if the given OBB is equivalent to this one, which means that they represent the same physical rotated
        rectangle.

        This is distinct from equality since there are multiple valid ways to represent the same rotated rectangle- for
        example, a 100x100 90deg OBB is equivalent to a 100x100 180deg OBB despite not being strictly equal.

        This equality is computed by comparing the corners of the OBB.
        """
        if self == other:
            return True

        corners = sorted(self.corners, key=lambda v: (v.x, v.y))
        other_corners = sorted(other.corners, key=lambda v: (v.x, v.y))

        return all(a.is_close(b) for a, b in zip(corners, other_corners, strict=True))

    def intersection_area(self, other: OBBox2) -> float:
        """Returns the area of the intersection of this OBB and another. Returns 0 if there is no overlap."""
        return _shapely.polygon_intersection_area(self.corners, other.corners)

    def intersection_over_union(self, other: OBBox2) -> float:
        if self.is_equivalent(other):
            return 1

        intersection_area = self.intersection_area(other)

        if intersection_area == 0:
            return 0

        union_area = (self.area + other.area) - intersection_area

        if union_area == 0:
            return 0

        return float(intersection_area / union_area)

    def contains_point(self, other: Vec2Like, *, tolerance: float = 1e-6) -> bool:
        x, y = (self.center - Vec2(other)).rotate(-self.rotation)
        w2, h2 = self.width / 2, self.height / 2
        w2 += tolerance
        h2 += tolerance

        return bool(-w2 <= x <= w2 and -h2 <= y <= h2)

    #
    # Python object methods
    #

    def __copy__(self) -> OBBox2:
        # OBB is immutable, just return self.
        return self

    @override
    def __hash__(self):
        return hash((self._center, self._rotation, self._size))

    def __replace__(self, /, **changes) -> OBBox2:
        return self.replace(**changes)

    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, self.__class__):
            return NotImplemented
        return self._center == other._center and self._size == other._size and self._rotation == other._rotation

    #
    # String formatting
    #

    @override
    def __format__(self, format_spec="") -> str:
        num_spec, options = parse_composite_format_spec(format_spec)
        cls = self.__class__.__name__ if NO_CLASS_OPTION not in options else ""

        vec_format_spec = f"{num_spec}:{options}x"
        center = format(self.center, vec_format_spec)
        size = format(self.size, vec_format_spec)
        rot = format(self.rotation, format_spec)

        if LONG_FORM in options:
            return f"{cls}(center={center}, size={size}, rotation={rot})"

        if SHORT_FORM in options:
            w, h = format_scalars(self.size, num_spec)
            return f"[{center}, {w} x {h}, {rot}]"

        rot = format(self.rotation, vec_format_spec)

        return f"{cls}({center}, {size}, {rot})"

    __str__ = __format__

    @override
    def __repr__(self) -> str:
        return self.__format__(":l")

    def __rich_repr__(self):
        yield "center", (self.center.x, self.center.y)
        yield "size", (self.size.x, self.size.y)
        yield "rotation", self.rotation.as_degrees()

    #
    # Pydantic
    #

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source: type[Any], handler: pydantic.GetCoreSchemaHandler
    ) -> pydantic_core.core_schema.CoreSchema:
        return custom_type_as_dict_schema(
            cls=cls,
            fields=dict(center=Vec2, size=Vec2, rotation=Angle),
            handler=handler,
        )
