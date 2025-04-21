# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from ._vecbase import VecBase
from .vec2 import Vec2


class Vec3(VecBase, dimensions=3):
    @property
    def x(self) -> float:
        return self._elements[0]

    @property
    def y(self) -> float:
        return self._elements[1]

    @property
    def z(self) -> float:
        return self._elements[2]

    @property
    def xy(self) -> Vec2:
        return Vec2(self.x, self.y)
