# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from typing import Literal, Self, overload, override

import numpy as np

from .angle import Angle
from .vec2d import Vec2D


class Matrix3:
    __slots__ = ("elements",)

    def __init__(self, a: float, b: float, c: float, d: float, e: float, f: float):
        super().__init__()
        self.elements = np.array([a, b, c, d, e, f], dtype=np.float32)

    @classmethod
    def identity(cls) -> Self:
        return cls(1, 0, 0, 0, 1, 0)

    @classmethod
    def translation(cls, tx: float, ty: float) -> Self:
        return cls(1, 0, tx, 0, 1, ty)

    @classmethod
    def scaling(cls, sx: float, sy: float) -> Self:
        return cls(sx, 0, 0, 0, sy, 0)

    @classmethod
    def rotation(cls, angle: Angle, direction: Literal["clockwise", "counterclockwise"] = "clockwise") -> Self:
        theta = angle.radians
        cos = np.cos(theta)
        sin = np.sin(theta)

        if direction == "clockwise":
            return cls(cos, sin, 0, -sin, cos, 0)
        return cls(cos, -sin, 0, sin, cos, 0)

    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, self.__class__):
            return NotImplemented
        return np.array_equiv(self.elements, other.elements)

    def __len__(self) -> int:
        return self.elements.size

    def __getitem__(self, index: int) -> float:
        return self.elements[index]

    def __iter__(self):
        return iter(self.elements)

    def _mat(self):
        return np.vstack([self.elements.reshape(2, 3), [0, 0, 1]])

    @overload
    def __matmul__(self, other: Self) -> Self: ...
    @overload
    def __matmul__(self, other: Vec2D) -> Vec2D: ...
    def __matmul__(self, other: Self | Vec2D) -> Self | Vec2D:
        match other:
            case Matrix3():
                result = self._mat() @ other._mat()
                return self.__class__(*result.reshape(-1)[:6])
            case Vec2D():
                return Vec2D(*(self._mat() @ (*other, 1))[:2])
            case _:  # type: ignore
                raise TypeError

    @override
    def __repr__(self) -> str:
        return f"Matrix3({','.join(f'{n:.4G}' for n in self)})"

    __str__ = __repr__
