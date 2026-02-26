# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""2D transformation matrixes

Refs:
- HTML DOMMatrix/DOMReadOnlyMatrix
    - https://drafts.fxtf.org/geometry/#DOMMatrix
    - https://developer.mozilla.org/en-US/docs/Web/API/DOMMatrix
- Scikit-Image's Transform
    - https://scikit-image.org/docs/stable/api/skimage.transform.html#skimage.transform.AffineTransform
- Skia's SkMatrix
    - https://api.skia.org/classSkMatrix.html#details
    - https://github.com/MicrosoftDocs/xamarin-docs/blob/live/docs/xamarin-forms/user-interface/graphics/skiasharp/transforms/matrix.md
- Three.js's Matrix3
    - https://threejs.org/docs/#api/en/math/Matrix3
"""

from __future__ import annotations

import functools
from collections.abc import Generator, Iterable, Iterator, Sequence
from typing import Any, ClassVar, Literal, SupportsFloat, cast, overload, override

import numpy as np
import pydantic
import pydantic_core

from glimmer.common.geometry._internals import create_pydantic_serializer, create_pydantic_vec_schema

from .angle import Angle, AngleOrDegrees
from .bbox2 import BBox2
from .scalar import format_scalars
from .string_formatting import (
    LONG_FORM,
    NO_CLASS_OPTION,
    SHORT_FORM,
    parse_composite_format_spec,
)
from .vec2 import Vec2, Vec2Like

type _6Elements = tuple[float, float, float, float, float, float]
type _9Elements = tuple[float, float, float, float, float, float, float, float, float]
type _NPMat = np.ndarray[tuple[int, ...], np.dtype[np.float64]]
type _NPMat3x3 = np.ndarray[tuple[int, int], np.dtype[np.float64]]
type _NPMatUnshaped = np.ndarray[tuple[int, ...], np.dtype[np.floating]]


# Matrix3 is row-major order. These are the indices to specific affine elements.
_SCALEX = 0  # horizontal scale factor
_SKEWX = 1  # horizontal skew factor
_TRANSX = 2  # horizontal translation
_SKEWY = 3  # vertical skew factor
_SCALEY = 4  # vertical scale factor
_TRANSY = 5  # vertical translation
_PERSP0 = 6  # x perspective factor
_PERSP1 = 7  # y perspective factor
_PERSP2 = 8  # perspective bias

_IDENTITY_ELEMENTS = np.array((1, 0, 0, 0, 1, 0, 0, 0, 1), dtype=np.float64)
_IDENTITY_ELEMENTS.setflags(write=False)
_ZERO_ELEMENTS = np.array((0, 0, 0, 0, 0, 0, 0, 0, 0), dtype=np.float64)
_ZERO_ELEMENTS.setflags(write=False)


_IS_ZERO = 0b001
_IS_IDENTITY = 0b010
_IS_PERSPECTIVE = 0b100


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

    NOTE: Matrices, like Vec2 and Vec3, should be considered immutable.
    NOTE: the matrix is represented in row-major order. When flattened, elements are arranged as:

    ```
        | m0, m1, m2 |
        | m3, m4, m5 |
        | m6, m7, m8 |
    ```

    NOTE: Unless explicitly set, the third row is `|0, 0, 1|`.
    NOTE: Rotations are clockwise.
    """

    __slots__ = ("_elements", "_flags")
    _elements: _NPMat
    _flags: int

    def __init__(
        self,
        elements: _6Elements | _9Elements | _NPMat3x3 | _NPMatUnshaped | Sequence[float],
        *,
        _flags: int | None = None,
    ):
        super().__init__()

        if isinstance(elements, np.ndarray):
            if elements.size == 6:
                elements = np.array((*elements.flat, 0, 0, 1), dtype=np.float64)

            assert elements.size == 9
            self._elements = elements.ravel().astype(np.float64)

        else:
            if len(elements) == 6:
                elements = (*elements, 0, 0, 1)

            elif len(elements) != 9:
                msg = f"Invalid number of elements, expected 6 or 9, got {len(elements)}"
                raise ValueError(msg)

            self._elements = np.array(elements, dtype=np.float64)

        if _flags is None:
            if np.array_equal(self._elements, _IDENTITY_ELEMENTS):
                _flags = _IS_IDENTITY
            elif not np.any(self._elements):
                _flags = _IS_ZERO
            elif not np.array_equal(self._elements[6:], [0, 0, 1]):
                _flags = _IS_PERSPECTIVE
            else:
                _flags = 0
        self._flags = _flags

    @property
    def _3x3(self) -> _NPMat3x3:
        return self._elements.reshape(3, 3)

    #
    # Creation
    #

    @classmethod
    @functools.cache
    def create_zero(cls) -> Matrix3:
        """Creates a zero matrix."""
        return cls(_ZERO_ELEMENTS, _flags=_IS_ZERO)

    @classmethod
    @functools.cache
    def create_identity(cls) -> Matrix3:
        """Creates an identity matrix."""
        return cls(_IDENTITY_ELEMENTS, _flags=_IS_IDENTITY)

    @overload
    @classmethod
    def create_translation(cls, tx: Vec2Like) -> Matrix3: ...
    @overload
    @classmethod
    def create_translation(cls, tx: SupportsFloat, ty: SupportsFloat) -> Matrix3: ...
    @overload
    @classmethod
    def create_translation(cls, tx: Vec2Like | SupportsFloat, ty: SupportsFloat | None = None) -> Matrix3: ...
    @classmethod
    def create_translation(cls, tx: Vec2Like | SupportsFloat, ty: SupportsFloat | None = None) -> Matrix3:
        """Creates a new matrix that translates by `(tx, ty)`.

        The returned matrix is:

        ```
            |  1   0  tx  |
            |  0   1  ty  |
            |  0   0   1  |
        ```
        """
        tx, ty = Vec2(tx, ty)
        assert ty is not None
        return cls((1, 0, tx, 0, 1, ty, 0, 0, 1))

    @overload
    @classmethod
    def create_scale(cls, sx: Vec2Like) -> Matrix3: ...
    @overload
    @classmethod
    def create_scale(cls, sx: SupportsFloat, sy: SupportsFloat | None = None) -> Matrix3: ...
    @overload
    @classmethod
    def create_scale(cls, sx: Vec2Like | SupportsFloat, sy: SupportsFloat | None = None) -> Matrix3: ...
    @classmethod
    def create_scale(cls, sx: Vec2Like | SupportsFloat, sy: SupportsFloat | None = None) -> Matrix3:
        """Creates a new matrix that scales by `(sx, xy)`.

        If `sy` is omitted, it's set the same as `sx`.

        The returned matrix is:

        ```
            | sx   0   0  |
            |  0  sy   0  |
            |  0   0   1  |
        ```
        """
        sx, sy = Vec2(sx, sx if sy is None and isinstance(sx, SupportsFloat) else sy)

        return cls((sx, 0, 0, 0, sy, 0, 0, 0, 1))

    @classmethod
    def create_rotation(
        cls,
        angle: AngleOrDegrees,
        pivot: Vec2Like | None = None,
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
        angle = Angle(degrees=angle)

        px, py = Vec2(pivot or (0, 0))

        sin_t, cos_t = angle.sincos()

        if px != 0 or py != 0:
            one_minus_cos_t = 1 - cos_t
            tx = (sin_t * py) + (one_minus_cos_t * px)
            ty = (-sin_t * px) + (one_minus_cos_t * py)
        else:
            tx, ty = 0, 0

        return cls((cos_t, -sin_t, tx, sin_t, cos_t, ty, 0, 0, 1))

    #
    # Specialized creation and serialization methods
    #

    @classmethod
    def create_from_column_major(cls, elements: _6Elements | _9Elements) -> Matrix3:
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

    def to_column_major(self) -> _9Elements:
        """Returns elements in **column-major** order."""
        transposed = tuple(self._3x3.transpose().flat)
        return cast(_9Elements, tuple(transposed))

    @classmethod
    def create_from_affine(cls, a: float, b: float, c: float, d: float, tx: float, ty: float) -> Matrix3:
        """This is for interoperability with tools like Canvas2D, CSS, DOMMatrix, and Skia. It can be interpreted as:
        ```
            | a,  c, tx |          |  scale-x,  skew-x,   translate-x |
            | b,  d, xy |    or    |  skew-y,   scale-y,  translate-y |
            | 0,  0,  1 |          |  0,        0,        1           |
        ```
        """
        return cls.create_from_column_major((a, b, c, d, tx, ty))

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
        ) = self._elements
        return (a, b, c, d, tx, ty)

    @classmethod
    def create_rect_to_rect(
        cls, src: BBox2, dst: BBox2, scale_to_fit: Literal["fill", "center", "start", "end"] = "fill"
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

        return Matrix3.create_from_affine(sx, 0, 0, sy, tx, ty)

    def to_css(self) -> str:
        """Returns the matrix as a CSS matrix transform.

        Ref:
        - https://developer.mozilla.org/en-US/docs/Web/CSS/transform-function/matrix
        """
        elements = [f"{e:0.6g}" for e in self.to_affine()]
        return f"matrix({', '.join(elements)})"

    #
    # Introspection
    #

    def is_zero(self) -> bool:
        return bool(self._flags & _IS_ZERO)

    def is_identity(self) -> bool:
        return bool(self._flags & _IS_IDENTITY)

    def is_nearly_identity(self, tolerance: float = 1e-6) -> bool:
        return np.allclose(self._elements, _IDENTITY_ELEMENTS, tolerance)

    def has_perspective(self) -> bool:
        """True if this matrix has any perspective factors."""
        return not np.array_equal(self._elements[6:], [0, 0, 1])

    def is_uniform_scale_translate(self, tolerance: float = 1e-6):
        """True if this transformation *at most* scales uniformly and translates.

        NOTE: Reflection is still considered uniform as long as the scale preserves sizes.
        """
        if self.has_perspective():
            return False

        scale_x = self._elements[_SCALEX]
        scale_y = self._elements[_SCALEY]
        skew_x = self._elements[_SKEWX]
        skew_y = self._elements[_SKEWY]
        return np.allclose([skew_x, skew_y, abs(scale_x)], [0, 0, abs(scale_y)], rtol=tolerance, atol=tolerance)

    def is_scale_translate(self, tolerance: float = 1e-6):
        """True if this transformation *at most* scales and translates. Non-uniform scale and reflection is allowed."""
        if self.has_perspective():
            return False

        skew_x = self._elements[_SKEWX]
        skew_y = self._elements[_SKEWY]
        return np.allclose([skew_x, skew_y], [0, 0], atol=tolerance)

    def is_uniform_scale(self, tolerance: float = 1e-6):
        mx, my = self._elements[_SCALEX], self._elements[_SCALEY]
        return np.isclose(abs(mx), abs(my), tolerance)

    def does_preserve_right_angles(self, tolerance: float = 1e-6):
        mx, my = self._elements[_SCALEX], self._elements[_SCALEY]
        # Check if the 2x2 rotation matrix preserves orthogonality (rotation/reflection)
        sx, sy = self._elements[_SKEWX], self._elements[_SKEWY]
        perp_dot = mx * my - sx * sy

        # if it's degenerate, it's definitely not a similarity transform.
        if np.isclose(perp_dot, 0, rtol=tolerance):
            return False

        # If the basis vectors are perpendicular, then it's uniform scale / reflection.
        if np.isclose(mx, my, tolerance) and np.isclose(sx, -sy, tolerance):
            return True
        if np.isclose(mx, -my, tolerance) and np.isclose(sx, sy, tolerance):  # noqa: SIM103
            return True

        return False

    def is_similarity(self, tolerance: float = 1e-6) -> bool:
        """True if this transformation only applies rotation, translation, reflection, and uniform scale.

        Visually this means that circles remain circles and right angles are preserved, shapes are **similar**.
        """
        if self.has_perspective():
            return False

        if not self.is_uniform_scale(tolerance=tolerance):
            return False

        if not self.does_preserve_right_angles(tolerance=tolerance):  # noqa: SIM103
            return False

        return True

    def get_scale(self) -> tuple[float, float]:
        """Returns the affine scale factors."""
        return self._elements[_SCALEX], self._elements[_SCALEY]

    def get_skew(self) -> tuple[float, float]:
        """Returns the affine skew factors."""
        return self._elements[_SKEWX], self._elements[_SKEWY]

    def get_translate(self) -> tuple[float, float]:
        """Returns the affine translate factors."""
        return self._elements[_TRANSX], self._elements[_TRANSY]

    #
    # Operations
    #

    def inverse(self) -> Matrix3:
        """Returns the inverse of this matrix.

        NOTE: If the matrix is non-invertable, this returns a zero matrix. You can check this with `.is_zero()`.
        """
        if self.is_identity():
            return self

        try:
            inv = np.linalg.inv(self._3x3)
        except np.linalg.LinAlgError:
            return self.__class__.create_zero()

        return self.__class__(cast(_NPMat3x3, inv))

    def concat(self, other: Matrix3) -> Matrix3:
        """Returns this matrix multiplied by `other`, `M = A * B`."""
        result = self._3x3 @ other._3x3
        return self.__class__(cast(_NPMat3x3, result))

    @overload
    def translate(self, tx: Vec2Like) -> Matrix3: ...
    @overload
    def translate(self, tx: SupportsFloat, ty: SupportsFloat) -> Matrix3: ...
    def translate(self, tx: Vec2Like | SupportsFloat, ty: SupportsFloat | None = None) -> Matrix3:
        """Shortcut to `self @ make_translation(tx, ty)"""
        return self @ Matrix3.create_translation(tx, ty)

    @overload
    def scale(self, sx: Vec2Like) -> Matrix3: ...
    @overload
    def scale(self, sx: SupportsFloat, sy: SupportsFloat | None = None) -> Matrix3: ...
    @overload
    def scale(self, sx: Vec2Like | SupportsFloat, sy: SupportsFloat | None = None) -> Matrix3: ...
    def scale(self, sx: Vec2Like | SupportsFloat, sy: SupportsFloat | None = None) -> Matrix3:
        """Shortcut to `self @ make_scale(sx, sy)."""
        return self @ Matrix3.create_scale(sx, sy)

    def rotate(
        self,
        angle: AngleOrDegrees,
        pivot: Vec2Like | None = None,
    ) -> Matrix3:
        """Shortcut to `self @ rotate(angle, pivot)`."""
        return self @ Matrix3.create_rotation(angle, pivot)

    #
    # Mapping
    #

    def _map_xyz(self, m33, x: float, y: float, z: float, *, perspective: bool) -> tuple[float, float]:
        x_, y_, z_ = m33 @ (x, y, z)

        if perspective:
            if z_:
                z_ = 1 / z_
            x_ = x_ * z_
            y_ = y_ * z_

        return x_, y_

    def map_origin(self) -> Vec2:
        """Returns `(0, 0)` multiplied by this matrix. Shortcut to `map_point(0, 0)`."""
        return self.map_point(0, 0)

    @overload
    def map_point(self, v_x: SupportsFloat, y: SupportsFloat) -> Vec2: ...
    @overload
    def map_point(self, v_x: Vec2Like) -> Vec2: ...
    def map_point(self, v_x: Vec2Like | SupportsFloat, y: SupportsFloat | None = None) -> Vec2:
        """Applies forward transformation to the given point."""
        if self._flags & _IS_ZERO:
            return Vec2(0, 0)
        if self._flags & _IS_IDENTITY:
            return Vec2(v_x, y)

        x, y = Vec2(v_x, y)

        x_, y_ = self._map_xyz(
            self._3x3,
            x,
            y,
            1.0,
            perspective=bool(self._flags & _IS_PERSPECTIVE),
        )

        return Vec2(x_, y_)

    def map_points(self, points: Iterable[Vec2Like]) -> Generator[Vec2]:
        """Applies forward transformation to the given points."""
        return (self.map_point(v) for v in points)

    def map_vector(self, vec: Vec2Like) -> Vec2:
        """Like `map_point()`, but ignores any translation.

        Ref:
        - https://api.skia.org/classSkMatrix.html#abafffbeeb2e2a17c2adb87170dc1ffeb"""
        if self._flags & _IS_ZERO:
            return Vec2(0, 0)
        if self._flags & _IS_IDENTITY:
            return Vec2(vec)

        x, y = Vec2(vec)
        m33 = self._3x3.copy()
        m33[0, 2] = 0
        m33[1, 2] = 0

        x_, y_ = self._map_xyz(
            m33,
            x,
            y,
            1.0,
            perspective=bool(self._flags & _IS_PERSPECTIVE),
        )
        return Vec2(x_, y_)

    def map_direction(self, direction: Vec2Like | Angle) -> Angle:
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

    #
    # Python object methods
    #

    @override
    def __hash__(self):
        return hash(self._elements.tobytes("A"))

    def __copy__(self) -> Matrix3:
        # Matrix is immutable, just return self.
        return self

    def __deepcopy__(self, memo):
        return self

    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, self.__class__):
            return NotImplemented
        return np.array_equal(self._elements, other._elements)

    @property
    def elements(self) -> np.flatiter[_NPMat]:
        return self._elements.flat

    def __len__(self) -> int:
        return self._elements.size

    def __getitem__(self, index: int) -> float:
        return self._elements[index]

    def __iter__(self) -> Iterator[float]:
        return iter(self.elements)

    @overload
    def __matmul__(self, other: Matrix3) -> Matrix3: ...
    @overload
    def __matmul__(self, other: Vec2) -> Vec2: ...
    def __matmul__(self, other: Matrix3 | Vec2) -> Matrix3 | Vec2:
        match other:
            case Matrix3():
                return self.concat(other)
            case Vec2():
                return self.map_point(other)
            case _:
                raise TypeError

    #
    # String formatting
    #

    @override
    def __format__(self, format_spec="") -> str:
        num_spec, options = parse_composite_format_spec(format_spec)
        cls = self.__class__.__name__ if NO_CLASS_OPTION not in options else ""

        elements = self._elements if self.has_perspective() else self._elements[:6]
        elements = format_scalars(elements, num_spec)
        elements_s = ", ".join(elements)

        if LONG_FORM in options:
            return f"{cls}([{elements_s}])"

        if SHORT_FORM in options:
            return f"[{elements_s}]"

        return f"{cls}({elements_s})"

    __str__ = __format__

    @override
    def __repr__(self) -> str:
        return self.__format__(":l")

    def __rich_repr__(self):
        elements = self._elements if self.has_perspective() else self._elements[:6]
        yield from (float(n) for n in elements)

    #
    # Pydantic
    #

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source: type[Any], handler: pydantic.GetCoreSchemaHandler
    ) -> pydantic_core.core_schema.CoreSchema:
        _6_elements_schema = create_pydantic_vec_schema(6)
        _9_elements_schema = create_pydantic_vec_schema(9)

        py_schema = pydantic_core.core_schema.union_schema(
            [
                pydantic_core.core_schema.is_instance_schema(cls),
                _6_elements_schema,
                _9_elements_schema,
            ]
        )

        schema = pydantic_core.core_schema.with_info_after_validator_function(
            function=lambda v, _: cls(v),
            schema=py_schema,
            serialization=pydantic_core.core_schema.plain_serializer_function_ser_schema(
                function=cls._serialize_pydantic
            ),
        )

        return schema

    @staticmethod
    def _serialize_pydantic(value: Matrix3) -> Sequence[float]:
        return list(value.elements)

    # Workaround for https://github.com/pydantic/pydantic/issues/7779#issuecomment-1775629521
    __pydantic_serializer__: ClassVar[pydantic_core.SchemaSerializer] = create_pydantic_serializer(_serialize_pydantic)
