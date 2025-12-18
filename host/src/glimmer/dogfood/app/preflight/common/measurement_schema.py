# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import overload

from loglady import CapturedException

from glimmer.common.geometry import Vec2, Vec3
from glimmer.common.result import Err, Ok, Result, map_either
from glimmer.common.schema import Schema
from glimmer.dogfood.app.common.image_publisher import NULL_IMAGE_PUBLISHER, IImagePublisher

from . import measurement as m


class MeasureError(Schema, frozen=True):
    message: str
    image: str | None = None
    error: CapturedException | None = None


class _Measurement[V](Schema, frozen=True):
    value: V
    image: str | None = None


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
def to_schema(r: None, /, *, image_publisher: IImagePublisher | None = None) -> None: ...
@overload
def to_schema(
    r: Ok[m.ScalarMeasurement], /, *, image_publisher: IImagePublisher | None = None
) -> ScalarMeasureResult: ...
@overload
def to_schema(r: Ok[m.XYMeasurement], /, *, image_publisher: IImagePublisher | None = None) -> XYMeasureResult: ...
@overload
def to_schema(r: Ok[m.XYZMeasurement], /, *, image_publisher: IImagePublisher | None = None) -> XYZMeasureResult: ...
@overload
def to_schema(r: Err[m.MeasureError], /, *, image_publisher: IImagePublisher | None = None) -> Err[MeasureError]: ...


def to_schema(r, /, *, image_publisher: IImagePublisher | None = None):
    if r is None:
        return None

    image_publisher = image_publisher or NULL_IMAGE_PUBLISHER

    return map_either(
        r,
        lambda measurement: measurement_to_schema(measurement, image_publisher=image_publisher),
        lambda error: measure_error_to_schema(error, image_publisher=image_publisher),
    )


def measurement_to_schema(
    measurement: m.ScalarMeasurement | m.XYMeasurement | m.XYZMeasurement, *, image_publisher: IImagePublisher
):
    image_url = image_publisher.get_image_url(measurement.image)

    match measurement:
        case m.ScalarMeasurement(value):
            return ScalarMeasurement.model_construct(
                # NOTE: Coerce to float here to avoid issues with np scalar types
                value=float(value),
                image=image_url,
            )
        case m.XYMeasurement(value):
            return XYMeasurement.model_construct(
                value=value,
                image=image_url,
            )
        case m.XYZMeasurement(value):
            return XYZMeasurement.model_construct(
                value=value,
                image=image_url,
            )


def measure_error_to_schema(error: m.MeasureError, *, image_publisher: IImagePublisher):
    image_url = image_publisher.get_image_url(error.image)
    return MeasureError.model_construct(
        message=error.message,
        error=CapturedException.create(error.error, stack_limit=5) if error.error else None,
        image=image_url,
    )
