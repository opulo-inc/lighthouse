# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from ._bboxbase import BBoxBase
from .bbox2d import BBox2D
from .vec3d import Vec3D


class BBox3D(BBoxBase, vectype=Vec3D):
    @property
    def xy(self) -> BBox2D:
        return BBox2D(self.start.xy, self.end.xy)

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
