# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import overload

from loglady import CapturedException

from glimmer.common.geometry import Vec2, Vec3
from glimmer.common.result import Err, Ok, Result, map_either
from glimmer.common.schema import Schema

from . import measurement as m


class MeasureError(Schema, frozen=True):
    message: str
    error: CapturedException | None = None


class _Measurement[V](Schema, frozen=True):
    value: V


class ScalarMeasurement(_Measurement[float], frozen=True):
    pass


class XYMeasurement(_Measurement[Vec2], frozen=True):
    pass


class XYZMeasurement(_Measurement[Vec3], frozen=True):
    pass


type ScalarMeasureResult = Result[ScalarMeasurement, MeasureError]
type XYMeasureResult = Result[XYMeasurement, MeasureError]
type XYZMeasureResult = Result[XYZMeasurement, MeasureError]


@overload
def to_schema(r: None, /) -> None: ...
@overload
def to_schema(r: Ok[m.ScalarMeasurement], /) -> ScalarMeasureResult: ...
@overload
def to_schema(r: Ok[m.XYMeasurement], /) -> XYMeasureResult: ...
@overload
def to_schema(r: Ok[m.XYZMeasurement], /) -> XYZMeasureResult: ...
@overload
def to_schema(r: Err[m.MeasureError], /) -> Err[MeasureError]: ...


def to_schema(r, /):
    if r is None:
        return None

    return map_either(
        r,
        measurement_to_schema,
        measure_error_to_schema,
    )


def measurement_to_schema(measurement: m.ScalarMeasurement | m.XYMeasurement | m.XYZMeasurement):
    match measurement:
        case m.ScalarMeasurement(value):
            return ScalarMeasurement.model_construct(
                # NOTE: Coerce to float here to avoid issues with np scalar types
                value=float(value),
            )
        case m.XYMeasurement(value):
            return XYMeasurement.model_construct(
                value=value,
            )
        case m.XYZMeasurement(value):
            return XYZMeasurement.model_construct(
                value=value,
            )


def measure_error_to_schema(error: m.MeasureError):
    return MeasureError.model_construct(
        message=error.message,
        error=CapturedException.create(error.error, stack_limit=5) if error.error else None,
    )
