# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""2D affine transformation matrixes

Refs:
- https://drafts.fxtf.org/geometry/#DOMMatrix
- https://developer.mozilla.org/en-US/docs/Web/API/DOMMatrix
- https://scikit-image.org/docs/stable/api/skimage.transform.html#skimage.transform.AffineTransform
- https://github.com/MicrosoftDocs/xamarin-docs/blob/live/docs/xamarin-forms/user-interface/graphics/skiasharp/transforms/matrix.md
- https://api.skia.org/classSkMatrix.html#details
- https://threejs.org/docs/#api/en/math/Matrix3
"""

from __future__ import annotations

import functools
from collections.abc import Generator, Iterable, Iterator
from typing import Any, Literal, SupportsFloat, cast, overload, override

import numpy as np
import pydantic
import pydantic_core

from glimmer.common.rich import rich_repr_as_repr

from .angle import Angle
from .bbox2d import BBox2D
from .vec2d import Vec2D, Vec2DLike

type _6Elements = tuple[float, float, float, float, float, float]
type _9Elements = tuple[float, float, float, float, float, float, float, float, float]
type _NPMat3x3 = np.ndarray[tuple[int, int], np.dtype[np.float64]]
type _NPMatUnshaped = np.ndarray[tuple[int, ...], np.dtype[np.floating]]


class Matrix3:
    """A 2D affine transformation matrix.

    This is an affine matrix for homogenous coordinates in ℝ²:

    ```
        | m11 m12 m13 |
        | m21 m22 m23 |
        |   0   0   1 |
    ```

    Where the identity matrix is:

    ```
        | 1 0 0 |
        | 0 1 0 |
        | 0 0 1 |
    ```

    NOTE: Matrices, like Vec2D and Vec3D, should be considered immutable.
    NOTE: the matrix is represented in row-major order. When flattened, elements are arranged as:

    ```
        | m0, m1, m2 |
        | m3, m4, m5 |
        | m6, m7, m8 |
    ```

    NOTE: The third row is implicitly always `|0, 0, 1|`.
    NOTE: Rotations are clockwise.
    """

    __slots__ = ("_elements",)
    _elements: _NPMat3x3

    def __init__(self, elements: _6Elements | _9Elements | _NPMat3x3 | _NPMatUnshaped):
        super().__init__()

        if isinstance(elements, np.ndarray):
            assert elements.size == 9
            self._elements = elements.astype(np.float64).reshape(3, 3)

        else:
            if len(elements) == 6:
                elements = (*elements, 0, 0, 1)

            elif len(elements) != 9:
                msg = f"Invalid number of elements, expected 6 or 9, got {len(elements)}"
                raise ValueError(msg)

            self._elements = np.array(elements, dtype=np.float64).reshape(3, 3)

    @classmethod
    @functools.cache
    def create_identity(cls) -> Matrix3:
        """Creates an identity matrix."""
        return cls((1, 0, 0, 0, 1, 0, 0, 0, 1))

    @overload
    @classmethod
    def create_translation(cls, tx: Vec2DLike) -> Matrix3: ...
    @overload
    @classmethod
    def create_translation(cls, tx: SupportsFloat, ty: SupportsFloat) -> Matrix3: ...
    @classmethod
    def create_translation(cls, tx: Vec2DLike | SupportsFloat, ty: SupportsFloat | None = None) -> Matrix3:
        """Creates a new matrix that translates by `(tx, ty)`.

        The returned matrix is:

        ```
            |  1   0  tx  |
            |  0   1  ty  |
            |  0   0   1  |
        ```
        """
        tx, ty = Vec2D.create(tx, ty)
        assert ty is not None
        return cls((1, 0, tx, 0, 1, ty, 0, 0, 1))

    @overload
    @classmethod
    def create_scale(cls, sx: Vec2DLike) -> Matrix3: ...
    @overload
    @classmethod
    def create_scale(cls, sx: SupportsFloat, sy: SupportsFloat | None = None) -> Matrix3: ...
    @classmethod
    def create_scale(cls, sx: Vec2DLike | SupportsFloat, sy: SupportsFloat | None = None) -> Matrix3:
        """Creates a new matrix that scales by `(sx, xy)`.

        If `sy` is omitted, it's set the same as `sx`.

        The returned matrix is:

        ```
            | sx   0   0  |
            |  0  sy   0  |
            |  0   0   1  |
        ```
        """
        sx, sy = Vec2D.create(sx, sx if sy is None and isinstance(sx, SupportsFloat) else sy)

        return cls((sx, 0, 0, 0, sy, 0, 0, 0, 1))

    @classmethod
    def create_rotation(
        cls,
        angle: Angle | float,
        pivot: Vec2DLike | None = None,
    ) -> Matrix3:
        """Creates a new matrix that rotates by `angle` with an optional pivot point.

        Angle is in degrees unless passed as an `Angle` instance.

        The returned matrix is:

        ```
            | cosθ  -sinθ   0  |
            | sinθ   cosθ   0  |
            |  0      0     1  |
        ```

        If `pivot` is specified, the returned matrix is:

        ```
            | cosθ  -sinθ   px'  |
            | sinθ   cosθ   py'  |
            |  0      0     1    |
        ```
        """
        if pivot is None:
            pivot = (0, 0)

        if not isinstance(angle, Angle):
            angle = Angle(degrees=angle)

        px, py = Vec2D.create(pivot)

        sin_t, cos_t = angle.sincos()

        if px != 0 or py != 0:
            one_minus_cos_t = 1 - cos_t
            tx = (sin_t * py) + (one_minus_cos_t * px)
            ty = (-sin_t * px) + (one_minus_cos_t * py)
        else:
            tx, ty = 0, 0

        return cls((cos_t, -sin_t, tx, sin_t, cos_t, ty, 0, 0, 1))

    @classmethod
    def from_column_major(cls, elements: _6Elements | _9Elements) -> Matrix3:
        """Creates a matrix from the given elements in **column-major** order.

        If six elements are specified, the resulting row-major matrix is:

        ```
            | m0, m2, m4 |
            | m1, m3, m5 |
            |  0,  0,  1 |
        ```

        If nine elements are specified, the resulting row-major matrix is:

        ```
            | m0, m3, m6 |
            | m1, m4, m7 |
            | m2, m5, m8 |
        ```
        """
        if len(elements) == 6:
            a, b, c, d, tx, ty = elements
            return cls((a, c, tx, b, d, ty, 0, 0, 1))

        (n0, n3, n6, n1, n4, n7, n2, n5, n8) = elements
        return cls((n0, n1, n2, n3, n4, n5, n6, n7, n8))

    @classmethod
    def create_rect_to_rect(
        cls, src: BBox2D, dst: BBox2D, scale_to_fit: Literal["fill", "center", "start", "end"] = "fill"
    ) -> Matrix3:
        """Creates a matrix that scales and translates `src` to `dst`.

        - `scale_to_fit` determines how this handles `src` and `dst` having different aspect ratios:
            - `"fill"` will ignore the `src` aspect ratio and fill `dst`.
            - `"center"` will preserve the `src` aspect ratio and align to the center of `dst`.
            - `"start"` will preserve the `src` aspect ratio and align to the left and top of `dst`.
            - `"end"` will preserve the `src` aspect ratio and align to the right and bottom of `dst`.

        NOTE: If either `src` or `dst` is empty, this returns the identity matrix.

        References:
        - https://api.skia.org/classSkMatrix.html#ab0d9c70cc312ef92202aca2b80161166
        """
        if src.is_empty() or dst.is_empty():
            return cls.create_identity()

        sx = dst.width / src.width
        sy = dst.height / src.height
        xlarger = False

        if scale_to_fit != "fill":
            if sx > sy:
                sx = sy
                xlarger = True
            else:
                sy = sx

        tx = dst.x1 - src.x1 * sx
        ty = dst.y1 - src.y1 * sy

        if scale_to_fit in ("center", "end"):
            if xlarger:
                diff = dst.width - src.width * sy
            else:
                diff = dst.height - src.height * sy

            if scale_to_fit == "center":
                diff *= 0.5

            if xlarger:
                tx += diff
            else:
                ty += diff

        return Matrix3.from_affine(sx, 0, 0, sy, tx, ty)

    def to_column_major(self) -> _9Elements:
        """Returns elements in **column-major** order."""
        transposed = tuple(self._elements.transpose().flat)
        return cast(_9Elements, tuple(transposed))

    @classmethod
    def from_affine(cls, a: float, b: float, c: float, d: float, tx: float, ty: float) -> Matrix3:
        """This is for interoperability with tools like Canvas2D, CSS, DOMMatrix, and Skia. It can be interpreted as:
        ```
            | a,  c, tx |          |  scale-x,  skew-x,   translate-x |
            | b,  d, xy |    or    |  skew-y,   scale-y,  translate-y |
            | 0,  0,  1 |          |  0,        0,        1           |
        ```
        """
        return cls.from_column_major((a, b, c, d, tx, ty))

    def to_affine(self) -> _6Elements:
        """Returns the affine portion of this matrix in **column-major** order."""
        (
            a,
            c,
            tx,
            b,
            d,
            ty,
            _,
            _,
            _,
        ) = self._elements.flatten()
        return (a, b, c, d, tx, ty)

    def to_css(self) -> str:
        """Returns the matrix as a CSS matrix transform.

        Ref:
        - https://developer.mozilla.org/en-US/docs/Web/CSS/transform-function/matrix
        """
        elements = [f"{e:0.6g}" for e in self.to_affine()]
        return f"matrix({', '.join(elements)})"

    def inverse(self) -> Matrix3:
        # NOTE: Technically it's possible to get a matrix that is non-invertable, but in graphics application such
        # instances are vanishingly rare, so we don't really handle it here. Numpy will raise a `LinAlgError` if the
        # matrix is indeed non-invertable.
        inv = np.linalg.inv(self._elements)
        return self.__class__(cast(_NPMat3x3, inv))

    def is_identity(self) -> bool:
        return np.array_equal(self._elements, ((1, 0, 0), (0, 1, 0), (0, 0, 1)))

    def concat(self, other: Matrix3) -> Matrix3:
        """Returns this matrix multiplied by `other`, `M = A * B`."""
        result = self._elements @ other._elements
        return self.__class__(cast(_NPMat3x3, result))

    def get_scale(self) -> Vec2D:
        """Returns the affine scale factors."""
        return Vec2D(self._elements[0][0], self._elements[1][1])

    def get_skew(self) -> Vec2D:
        """Returns the affine skew factors."""
        return Vec2D(self._elements[0][1], self._elements[1][0])

    def get_translate(self) -> Vec2D:
        """Returns the affine translate factors."""
        return Vec2D(self._elements[0][2], self._elements[1][2])

    def map_origin(self) -> Vec2D:
        """Returns `(0, 0)` multiplied by this matrix."""
        return self.map_point(0, 0)

    @overload
    def map_point(self, v_x: SupportsFloat, y: SupportsFloat) -> Vec2D: ...
    @overload
    def map_point(self, v_x: Vec2DLike) -> Vec2D: ...
    def map_point(self, v_x: Vec2DLike | SupportsFloat, y: SupportsFloat | None = None) -> Vec2D:
        """Applies forward transformation to the given point."""
        x, y = Vec2D.create(v_x, y)

        return Vec2D(*(self._elements @ (x, y, 1))[:2])

    def map_points(self, points: Iterable[Vec2DLike]) -> Generator[Vec2D]:
        """Applies forward transformation to the given points."""
        return (self.map_point(v) for v in points)

    def map_vector(self, vec: Vec2DLike) -> Vec2D:
        """Like `map_point()`, but ignores any translation.

        Ref:
        - https://api.skia.org/classSkMatrix.html#abafffbeeb2e2a17c2adb87170dc1ffeb"""
        x, y = Vec2D.create(vec)
        elems = self._elements.copy()
        elems[0, 2] = 0
        elems[1, 2] = 0
        return Vec2D(*(elems @ (x, y, 1))[:2])

    def map_direction(self, direction: Vec2DLike | Angle) -> Angle:
        """Shortcut for map_vector with a vector or angle that returns the resulting vector's rotation"""
        if isinstance(direction, Angle):
            direction = direction.direction()

        mapped = self.map_vector(direction)

        return mapped.angle()

    def map_radius(self, r: SupportsFloat) -> float:
        """Applies forward transformation to a *radius*.

        This works by constructing a circle in source space and transforming it into destination space. Since the
        transformation may contain skew or perspective, the result could be an ellipse. Therefore the geometric mean
        of the ellipse's radii is calculated and returned.

        Ref:
        - https://api.skia.org/classSkMatrix.html#a0371b96d06a6cd5129fe01ea30dd3e32
        """
        vo = self.map_point(0, 0)
        v0 = self.map_point(r, 0)
        v1 = self.map_point(0, r)
        d0 = (v0 - vo).magnitude()
        d1 = (v1 - vo).magnitude()
        return np.sqrt(d0 * d1)

    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, self.__class__):
            return NotImplemented
        return np.array_equal(self._elements, other._elements)

    @property
    def elements(self) -> np.flatiter[_NPMat3x3]:
        return self._elements.flat

    def __len__(self) -> int:
        return self._elements.size

    def __getitem__(self, index: int) -> float:
        return self._elements.flat[index]

    def __iter__(self) -> Iterator[float]:
        return iter(self.elements)

    @overload
    def __matmul__(self, other: Matrix3) -> Matrix3: ...
    @overload
    def __matmul__(self, other: Vec2D) -> Vec2D: ...
    def __matmul__(self, other: Matrix3 | Vec2D) -> Matrix3 | Vec2D:
        match other:
            case Matrix3():
                return self.concat(other)
            case Vec2D():
                return self.map_point(other)
            case _:
                raise TypeError

    def __rich_repr__(self):
        yield from (float(n) for n in self.elements[:6])

    __repr__ = rich_repr_as_repr

    @override
    def __format__(self, format_spec="") -> str:
        elements = (format(el, format_spec) for el in self.elements[:6])
        return f"Matrix3 [{', '.join(elements)}]"

    __str__ = __format__

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source: type[Any], handler: pydantic.GetCoreSchemaHandler
    ) -> pydantic_core.core_schema.CoreSchema:
        _6_elements_schema = pydantic_core.core_schema.tuple_schema([pydantic_core.core_schema.float_schema()] * 6)
        _9_elements_schema = pydantic_core.core_schema.tuple_schema([pydantic_core.core_schema.float_schema()] * 9)
        elements_schema = pydantic_core.core_schema.union_schema([_6_elements_schema, _9_elements_schema])

        schema = pydantic_core.core_schema.with_info_after_validator_function(
            function=lambda v, _: cls(v),
            schema=elements_schema,
            serialization=pydantic_core.core_schema.plain_serializer_function_ser_schema(
                function=lambda v: list(v.elements)
            ),
        )

        # Workaround for https://github.com/pydantic/pydantic/issues/7779#issuecomment-1775629521
        cls.__pydantic_serializer__ = pydantic_core.SchemaSerializer(schema)

        return schema
