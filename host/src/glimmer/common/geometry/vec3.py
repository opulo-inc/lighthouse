# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from collections.abc import Sequence
from typing import SupportsFloat, overload

import numpy as np

from ._vecbase import VecBase
from .vec2 import Vec2, Vec2Like

type TupleXYZ = tuple[float, float, float]
type Vec3Like = Vec3 | TupleXYZ | tuple[float, float, float] | Sequence[float]


class Vec3(VecBase, dimensions=3):
    @overload
    def __init__(self, /): ...
    @overload
    def __init__(self, xyz: Vec3Like, /): ...
    @overload
    def __init__(self, x: SupportsFloat, y: SupportsFloat, z: SupportsFloat, /): ...
    @overload
    def __init__(self, xy: Vec2Like, z: SupportsFloat, /): ...

    def __init__(
        self,
        x_or_xy_or_xyz: Vec2Like | Vec3Like | SupportsFloat | None = None,
        y_or_z: SupportsFloat | None = None,
        z: SupportsFloat | None = None,
        /,
    ):
        """Creates a Vec3 from the given arguments:

        - If `x`, `y`, and `z` are `float`, returns `Vec3(x, y, z)`.
        - If `x` is a `tuple[float, float, float]` or a sequence of `float`s of length `3`, returns `Vec3(*x)`
        - If `x` is a `tuple[float, float]` or a sequence of `float`s of length `2`, returns `Vec3(*x, y)`, where `y` becomes `z`.
        - If `x` is a `Vec3`, returns `x`. (See note)
        - Otherwise raises a `ValueError`.

        NOTE: The case of `isinstance(x, Vec3)` is handled by the metaclass, which avoids unnecessarily creating a
        new `Vec3` instance.
        """
        match x_or_xy_or_xyz:
            case SupportsFloat() if y_or_z is not None and z is not None:
                super().__init__(x_or_xy_or_xyz, y_or_z, z)
            case tuple() | Sequence() | Vec2() if len(x_or_xy_or_xyz) == 2 and y_or_z is not None:
                super().__init__(*x_or_xy_or_xyz, y_or_z)
            case tuple() | Sequence() | Vec3() if len(x_or_xy_or_xyz) == 3:
                # NOTE: The metaclass will always handle the Vec3() case, but it's included here for completeness.
                super().__init__(*x_or_xy_or_xyz)
            case np.ndarray():
                super().__init__(*x_or_xy_or_xyz.flat)
            case None if y_or_z is None and z is None:
                super().__init__(0, 0, 0)
            case _:
                # NOTE: Always call superclass __init__ before raising exceptions to prevent errors if __repr__/__str__
                # is called while printing the backtrace.
                super().__init__(0, 0, 0)
                clsname = self.__class__.__name__
                msg = f"{clsname}() expects either two floats, a tuple or sequence of two floats, or a {clsname}, received x={x_or_xy_or_xyz!r} y={y_or_z!r} {z=!r}"
                raise ValueError(msg)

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

    @property
    def xz(self) -> Vec2:
        return Vec2(self.x, self.z)

    @property
    def yz(self) -> Vec2:
        return Vec2(self.y, self.z)
