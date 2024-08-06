# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from decimal import Decimal

from glimmer.common.math._bboxbase import BBoxBase

from .vec2d import Vec2D


class BBox2D(BBoxBase[Vec2D]):
    __VecT__ = Vec2D

    @property
    def w(self) -> Decimal:
        return self.x2 - self.x1

    @property
    def h(self) -> Decimal:
        return self.y2 - self.y1

    @property
    def x1(self) -> Decimal:
        return self.start.x

    @property
    def y1(self) -> Decimal:
        return self.start.y

    @property
    def x2(self) -> Decimal:
        return self.end.x

    @property
    def y2(self) -> Decimal:
        return self.end.y

    @property
    def top_left(self) -> Vec2D:
        return Vec2D(self.x1, self.y2)

    @property
    def top_right(self) -> Vec2D:
        return Vec2D(self.x2, self.y2)

    @property
    def bottom_right(self) -> Vec2D:
        return Vec2D(self.x2, self.y1)

    @property
    def bottom_left(self) -> Vec2D:
        return Vec2D(self.x1, self.y1)


print(BBox2D.__generic_bases__)
