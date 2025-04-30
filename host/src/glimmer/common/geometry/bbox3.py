# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from ._bboxbase import BBoxBase
from .bbox2 import BBox2
from .vec3 import Vec3, Vec3Like


class BBox3(BBoxBase[Vec3, Vec3Like], vectype=Vec3):
    @property
    def xy(self) -> BBox2:
        return BBox2(self.start.xy, self.end.xy)

    @property
    def xz(self) -> BBox2:
        return BBox2(self.start.xz, self.end.xz)

    @property
    def yz(self) -> BBox2:
        return BBox2(self.start.yz, self.end.yz)

    @property
    def w(self) -> float:
        return self.x2 - self.x1

    @property
    def h(self) -> float:
        return self.y2 - self.y1

    @property
    def d(self) -> float:
        return self.z2 - self.z1

    @property
    def x1(self) -> float:
        return self.start.x

    @property
    def y1(self) -> float:
        return self.start.y

    @property
    def z1(self) -> float:
        return self.start.z

    @property
    def x2(self) -> float:
        return self.end.x

    @property
    def y2(self) -> float:
        return self.end.y

    @property
    def z2(self) -> float:
        return self.end.z
