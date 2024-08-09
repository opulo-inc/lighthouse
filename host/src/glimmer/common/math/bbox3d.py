# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from decimal import Decimal

from glimmer.common.math._bboxbase import BBoxBase

from .vec3d import Vec3D


class BBox3D(BBoxBase[Vec3D]):
    @property
    def w(self) -> Decimal:
        return self.x2 - self.x1

    @property
    def h(self) -> Decimal:
        return self.y2 - self.y1

    @property
    def d(self) -> Decimal:
        return self.z2 - self.z1

    @property
    def x1(self) -> Decimal:
        return self.start.x

    @property
    def y1(self) -> Decimal:
        return self.start.y

    @property
    def z1(self) -> Decimal:
        return self.start.z

    @property
    def x2(self) -> Decimal:
        return self.end.x

    @property
    def y2(self) -> Decimal:
        return self.end.y

    @property
    def z2(self) -> Decimal:
        return self.end.z
