# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import TYPE_CHECKING, Self

from ._bboxbase import BBoxBase
from .vec2d import Vec2D, Vec2DLike

if TYPE_CHECKING:
    from .matrix3 import Matrix3


class BBox2D(BBoxBase, vectype=Vec2D):
    @classmethod
    def create_center_and_size(cls, center: Vec2DLike, size: Vec2DLike):
        center = Vec2D.create(center)
        extents = Vec2D.create(size).scale(0.5)
        start = center - extents
        end = center + extents
        return cls(start, end)

    @property
    def w(self) -> float:
        return self.x2 - self.x1

    @property
    def h(self) -> float:
        return self.y2 - self.y1

    @property
    def width(self) -> float:
        return self.w

    @property
    def height(self) -> float:
        return self.h

    @property
    def x1(self) -> float:
        return self.start.x

    @property
    def y1(self) -> float:
        return self.start.y

    @property
    def x2(self) -> float:
        return self.end.x

    @property
    def y2(self) -> float:
        return self.end.y

    @property
    def left(self) -> float:
        return self.x1

    @property
    def right(self) -> float:
        return self.x2

    @property
    def top(self) -> float:
        return self.y1

    @property
    def bottom(self) -> float:
        return self.y2

    @property
    def top_left(self) -> Vec2D:
        return Vec2D(self.x1, self.y1)

    @property
    def top_right(self) -> Vec2D:
        return Vec2D(self.x2, self.y1)

    @property
    def bottom_right(self) -> Vec2D:
        return Vec2D(self.x2, self.y2)

    @property
    def bottom_left(self) -> Vec2D:
        return Vec2D(self.x1, self.y2)

    @property
    def corners(self) -> tuple[Vec2D, Vec2D, Vec2D, Vec2D]:
        return (self.top_left, self.top_right, self.bottom_right, self.bottom_left)

    def transform(self, matrix: Matrix3) -> Self:
        """Applies the given transformation matrix and returns a new bounding box.

        This applies the matrix to the box's start and end points and constructs a new box from the transformed points.

        NOTE: This may produce unexpected results for non-similar transformations - perspective, skew, non-uniform
        scale, etc.
        """
        start, end = matrix.map_points((self.start, self.end))
        return self.__class__(start, end)
