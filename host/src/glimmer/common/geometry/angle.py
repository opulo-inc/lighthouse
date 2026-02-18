# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import math
from enum import IntEnum
from typing import TYPE_CHECKING, Any, ClassVar, Self, overload, override

import pydantic
import pydantic_core

from glimmer.common.geometry._internals import InstancePassthroughMeta, create_pydantic_serializer

from .scalar import format_scalar
from .string_formatting import (
    HUMAN_OPTION,
    LONG_FORM,
    NO_CLASS_OPTION,
    SHORT_FORM,
    parse_composite_format_spec,
)

if TYPE_CHECKING:
    from .vec2 import Vec2


class _AngleKind(IntEnum):
    radians = 0
    degrees = 1


type AngleOrDegrees = Angle | float


class Angle(metaclass=InstancePassthroughMeta, instance_args=("radians", "degrees")):
    """Angle wraps a value in degrees or radians and keeps the internal representation the same throughout operations,
    this reduces floating-point errors when dealing with math on angles represented as whole integer degrees."""

    __slots__ = (
        "_kind",
        "_value",
    )

    _value: float
    _kind: _AngleKind

    @overload
    def __init__(self): ...
    @overload
    def __init__(self, *, radians: float | Angle): ...
    @overload
    def __init__(self, *, degrees: float | Angle): ...
    def __init__(self, *, radians: float | Angle | None = None, degrees: float | Angle | None = None):
        super().__init__()
        if radians is not None and degrees is not None:
            msg = "Angle() takes either radians or degrees, not both"
            raise ValueError(msg)

        if radians is not None:
            self._kind = _AngleKind.radians
            self._value = radians.radians if isinstance(radians, Angle) else radians
        elif degrees is not None:
            self._kind = _AngleKind.degrees
            self._value = degrees.degrees if isinstance(degrees, Angle) else degrees
        else:
            self._kind = _AngleKind.degrees
            self._value = 0

    @classmethod
    def zero(cls) -> Self:
        return cls(degrees=0)

    def as_radians(self) -> Self:
        return self.__class__(radians=self.radians)

    def as_degrees(self) -> Self:
        return self.__class__(degrees=self.degrees)

    def like(self, other: Self) -> Self:
        """Returns an angle that's the same kind (degrees/radians) as this angle."""
        if self._kind == other._kind:
            return self
        match other._kind:
            case _AngleKind.radians:
                return self.as_radians()
            case _AngleKind.degrees:
                return self.as_degrees()

    #
    # Properties
    #

    @property
    def radians(self) -> float:
        match self._kind:
            case _AngleKind.radians:
                return self._value
            case _AngleKind.degrees:
                return math.radians(self._value)

    @property
    def degrees(self) -> float:
        match self._kind:
            case _AngleKind.radians:
                return math.degrees(self._value)
            case _AngleKind.degrees:
                return self._value

    @property
    def turns(self) -> float:
        match self._kind:
            case _AngleKind.radians:
                return self.radians / math.tau
            case _AngleKind.degrees:
                return self.degrees / 360

    @property
    def unit(self) -> str:
        match self._kind:
            case _AngleKind.radians:
                return "radians"
            case _AngleKind.degrees:
                return "degrees"

    def sincos(self) -> tuple[float, float]:
        if self._kind == _AngleKind.degrees:
            match self.normalize().degrees:
                case 0 | 360:
                    return 0, 1
                case 90:
                    return 1, 0
                case 180:
                    return 0, -1
                case 270:
                    return -1, 0
                case _:
                    pass

        return self._sincos_rad()

    def _sincos_rad(self):
        radians = self.radians
        cos = math.cos(radians)
        sin = math.sin(radians)
        return sin, cos

    #
    # Operations
    #

    def normalize(self) -> Self:
        """Returns the angle normalized within 0 to 360 degrees."""
        match self._kind:
            case _AngleKind.radians:
                theta = self._value % math.tau
                if theta < 0:
                    theta += math.tau
                return self.__class__(radians=theta)
            case _AngleKind.degrees:
                theta = self._value % 360
                if theta < 0:
                    theta += 360
                return self.__class__(degrees=theta)

    def normalize_180(self) -> Self:
        """Returns the angle normalized within -180 to +180 degrees."""
        return self._normalize(
            clip_radians=math.pi,
            step_radians=math.tau,
            clip_degrees=180,
            step_degrees=360,
        )

    def normalize_90(self) -> Self:
        """Returns the angle normalized within -90 to +90 degrees."""
        return self._normalize(
            clip_radians=math.pi / 2,
            step_radians=math.pi,
            clip_degrees=90,
            step_degrees=180,
        )

    def normalize_45(self) -> Self:
        """Returns the angle normalized with -45 to +45 degrees, essentially returning the distance from this angle
        to the nearest 90 degree angle."""
        return self._normalize(
            clip_radians=math.pi / 4,
            step_radians=math.pi / 2,
            clip_degrees=45,
            step_degrees=90,
        )

    def _normalize(self, *, clip_radians: float, step_radians: float, clip_degrees: float, step_degrees: float) -> Self:
        theta = self._value
        match self._kind:
            case _AngleKind.radians:
                return self.__class__(radians=self._normalize_theta(theta, clip_radians, step_radians))
            case _AngleKind.degrees:
                return self.__class__(degrees=self._normalize_theta(theta, clip_degrees, step_degrees))

    def _normalize_theta(self, theta: float, clip: float, step: float) -> float:
        while abs(theta) > clip:
            theta += step if theta < 0 else -step
        return theta

    def flip(self) -> Self:
        """If this angle is counterclockwise, returns the clockwise version and vice-versa."""
        match self._kind:
            case _AngleKind.radians:
                theta = math.tau - self.normalize().radians
                return self.__class__(radians=theta)
            case _AngleKind.degrees:
                theta = 360 - self.normalize().degrees
                return self.__class__(degrees=theta)

    #
    # Measurement
    #

    def direction(self) -> Vec2:
        """Returns a unit vector rotated in this angle's direction."""
        from .vec2 import Vec2  # noqa: PLC0415 - required to avoid circular imports

        sin, cos = self.sincos()
        return Vec2(cos, sin)

    def distance(self, other: Self) -> Self:
        """Returns the smallest angle between this angle and another, such that `a + a.distance(b) == b`"""
        match self._kind:
            case _AngleKind.radians:
                x = self.normalize().radians
                y = other.normalize().radians
                a = y - x
                dist = (a + math.pi) % math.tau - math.pi
                return self.__class__(radians=dist)
            case _AngleKind.degrees:
                x = self.normalize().degrees
                y = other.normalize().degrees
                a = y - x
                dist = (a + 180) % 360 - 180
                return self.__class__(degrees=dist)

    #
    # Python object methods
    #

    @override
    def __hash__(self):
        return hash((self._kind, self._value))

    def __copy__(self) -> Angle:
        # Angle is immutable, just return self.
        return self

    def __deepcopy__(self, memo):
        return self

    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, self.__class__):
            return NotImplemented
        return self._value == other.like(self)._value

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, self.__class__):
            return NotImplemented
        return self._value < other.like(self)._value

    def __le__(self, other: object) -> bool:
        if not isinstance(other, self.__class__):
            return NotImplemented
        return self < other or self == other

    def __gt__(self, other: object) -> bool:
        if not isinstance(other, self.__class__):
            return NotImplemented
        return self._value > other.like(self)._value

    def __ge__(self, other: object) -> bool:
        if not isinstance(other, self.__class__):
            return NotImplemented
        return self > other or self == other

    def __pos__(self) -> Self:
        return self

    def __neg__(self) -> Self:
        match self._kind:
            case _AngleKind.radians:
                return self.__class__(radians=-self._value)
            case _AngleKind.degrees:
                return self.__class__(degrees=-self._value)

    def __abs__(self) -> Self:
        match self._kind:
            case _AngleKind.radians:
                return self.__class__(radians=abs(self._value))
            case _AngleKind.degrees:
                return self.__class__(degrees=abs(self._value))

    def __add__(self, other: Self) -> Self:
        match self._kind:
            case _AngleKind.radians:
                return self.__class__(radians=self._value + other.radians)
            case _AngleKind.degrees:
                return self.__class__(degrees=self._value + other.degrees)

    def __sub__(self, other: Self) -> Self:
        match self._kind:
            case _AngleKind.radians:
                return self.__class__(radians=self._value - other.radians)
            case _AngleKind.degrees:
                return self.__class__(degrees=self._value - other.degrees)

    def __mul__(self, other: float) -> Self:
        match self._kind:
            case _AngleKind.radians:
                return self.__class__(radians=self._value * other)
            case _AngleKind.degrees:
                return self.__class__(degrees=self._value * other)

    def __div__(self, other: float) -> Self:
        match self._kind:
            case _AngleKind.radians:
                return self.__class__(radians=self._value * other)
            case _AngleKind.degrees:
                return self.__class__(degrees=self._value * other)

    #
    # Comparison
    #

    # Default rel and abs chosen for 0.001 degree precision
    def is_close(self, other: Angle, rel: float = 0.001, abs: float = 0.001) -> bool:
        return math.isclose(self.degrees, other.degrees, rel_tol=rel, abs_tol=abs)

    #
    # String formatting
    #

    @override
    def __format__(self, format_spec="") -> str:
        num_spec, options = parse_composite_format_spec(format_spec)
        cls = self.__class__.__name__ if NO_CLASS_OPTION not in options else ""

        v = self if HUMAN_OPTION not in options else self.as_degrees()

        value = format_scalar(v._value, num_spec)

        if LONG_FORM in options:
            return f"{cls}({v.unit}={value})"

        if SHORT_FORM in options:
            unit = "°" if v.unit == "degrees" else "rad"
            return f"{value}{unit}"

        unit = "deg" if v.unit == "degrees" else "rad"

        if not cls:
            return f"{value} {unit}"

        return f"{cls}({value} {unit})"

    __str__ = __format__

    @override
    def __repr__(self) -> str:
        return self.__format__(":l")

    def __rich_repr__(self):
        yield self.unit, self._value

    #
    # Pydantic
    #

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source: type[Any], handler: pydantic.GetCoreSchemaHandler
    ) -> pydantic_core.core_schema.CoreSchema:
        cs = pydantic_core.core_schema

        from_float_schema = cs.no_info_after_validator_function(
            lambda v: cls(degrees=v),
            cs.float_schema(),
        )

        from_instance_schema = cs.is_instance_schema(cls)

        return cs.json_or_python_schema(
            json_schema=from_float_schema,
            python_schema=cs.union_schema(
                [
                    from_float_schema,
                    from_instance_schema,
                ]
            ),
            serialization=cs.plain_serializer_function_ser_schema(cls._serialize_pydantic),
        )

    @classmethod
    def __get_pydantic_json_schema__(
        cls, core_schema: pydantic_core.core_schema.CoreSchema, handler: pydantic.GetJsonSchemaHandler
    ) -> pydantic.json_schema.JsonSchemaValue:
        json_schema = handler(core_schema)
        json_schema["description"] = "angle in degrees"
        return json_schema

    @staticmethod
    def _serialize_pydantic(value: Angle) -> float:
        return value.degrees

    # Workaround for https://github.com/pydantic/pydantic/issues/7779#issuecomment-1775629521
    __pydantic_serializer__: ClassVar[pydantic_core.SchemaSerializer] = create_pydantic_serializer(_serialize_pydantic)
