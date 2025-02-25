# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import override

import shapely

from glimmer.common.rich import rich_repr_as_repr

from .angle import Angle
from .bbox2d import BBox2D
from .vec2d import Vec2D, Vec2DLike


class OBBox2D:
    """An oriented 2-dimensional bounding box."""

    __slots__ = ("_center", "_rotation", "_size")

    _center: Vec2D
    _size: Vec2D
    _rotation: Angle

    def __init__(self, center: Vec2DLike, size: Vec2DLike, rotation: Angle):
        super().__init__()
        self._center = Vec2D.create(center)
        self._size = Vec2D.create(size)
        self._rotation = rotation

    def replace(
        self,
        center: Vec2DLike | None = None,
        size: Vec2DLike | None = None,
        rotation: Angle | None = None,
    ) -> OBBox2D:
        return OBBox2D(
            center=center if center is not None else self.center,
            size=size if size is not None else self.size,
            rotation=rotation if rotation is not None else self.rotation,
        )

    @property
    def center(self) -> Vec2D:
        return self._center

    @property
    def size(self) -> Vec2D:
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
    def top_left(self) -> Vec2D:
        """The top-left corner of the OBB. Note that "top-left" is designated before rotation, so this point isn't
        necessarily the top-leftmost point."""
        return self.center + Vec2D(-self.width / 2, -self.height / 2).rotate(self._rotation)

    @property
    def top_right(self) -> Vec2D:
        return self.center + Vec2D(self.width / 2, -self.height / 2).rotate(self._rotation)

    @property
    def bottom_right(self) -> Vec2D:
        return self.center + Vec2D(self.width / 2, self.height / 2).rotate(self._rotation)

    @property
    def bottom_left(self) -> Vec2D:
        return self.center + Vec2D(-self.width / 2, self.height / 2).rotate(self._rotation)

    @property
    def corners(self) -> tuple[Vec2D, Vec2D, Vec2D, Vec2D]:
        return (self.top_left, self.top_right, self.bottom_right, self.bottom_left)

    @property
    def bbox2d(self) -> BBox2D:
        return BBox2D.from_points(*self.corners)

    def with_rotation(self, rotation: Angle) -> OBBox2D:
        return self.replace(rotation=rotation)

    def rotate(self, rotation: Angle) -> OBBox2D:
        return self.replace(rotation=self.rotation + rotation)

    def with_center(self, center: Vec2DLike) -> OBBox2D:
        return self.replace(center=center)

    def translate(self, offset: Vec2DLike) -> OBBox2D:
        return self.replace(center=self.center + Vec2D.create(offset))

    def with_size(self, size: Vec2DLike) -> OBBox2D:
        return self.replace(size=size)

    def swap_dimensions(self) -> OBBox2D:
        """Returns an equivalent OBB but with width and height swapped. Rotation is normalized."""
        width, height = self.height, self.width

        rotation = (self.rotation + Angle(degrees=90)).normalized_90()

        return OBBox2D(self.center, (width, height), rotation)

    def is_equivalent(self, other: OBBox2D) -> bool:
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

    def intersection_area(self, other: OBBox2D) -> float:
        """Returns the area of the intersection of this OBB and another. Returns 0 if there is no overlap."""
        p1 = shapely.Polygon(self.corners)
        p2 = shapely.Polygon(other.corners)
        overlap = shapely.intersection(p1, p2)

        if shapely.is_empty(overlap):
            return 0

        return shapely.area(overlap)

    def intersection_over_union(self, other: OBBox2D) -> float:
        if self.is_equivalent(other):
            return 1

        intersection_area = self.intersection_area(other)

        if intersection_area == 0:
            return 0

        union_area = (self.area + other.area) - intersection_area

        if union_area == 0:
            return 0

        return intersection_area / union_area

    def normalized(self) -> OBBox2D:
        obb = self
        if obb.width < obb.height:
            obb = obb.swap_dimensions()

        rot = obb.rotation.normalized_90()

        return obb.with_rotation(rot)

    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, self.__class__):
            return NotImplemented
        return self._center == other._center and self._size == other._size and self._rotation == other._rotation

    def __rich_repr__(self):
        yield "center", (self.center.x, self.center.y)
        yield "size", (self.size.x, self.size.y)
        yield "rotation", self.rotation

    __repr__ = rich_repr_as_repr

    @override
    def __format__(self, format_spec="") -> str:
        center = format(self.center, format_spec)
        sx = format(self.size.x, format_spec)
        sy = format(self.size.y, format_spec)
        rot = format(self.rotation, format_spec + "~")
        return f"OBBox2D @ {center} {sx} x {sy} {rot}"

    __str__ = __format__
