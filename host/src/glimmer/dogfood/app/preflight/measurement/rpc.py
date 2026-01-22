# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import overload

from loglady import CapturedException

from glimmer.common.geometry import Vec2, Vec3
from glimmer.common.result import Err, Ok, Result
from glimmer.common.schema import Schema
from glimmer.dogfood.app.managed_images import ImageRef

from . import types as m


class Error(Schema, frozen=True):
    message: str
    error: CapturedException | None = None
    image_url: str | None = None


class ScalarMeasurement(Schema, frozen=True):
    value: float
    image_url: str | None = None


class XYMeasurement(Schema, frozen=True):
    value: Vec2
    image_url: str | None = None


class XYZMeasurement(Schema, frozen=True):
    value: Vec3
    image_url: str | None = None


type ScalarResult = Result[ScalarMeasurement, Error]
type XYResult = Result[XYMeasurement, Error]
type XYZResult = Result[XYZMeasurement, Error]


@overload
def to_schema(value: None, /) -> None: ...
@overload
def to_schema(value: Ok[m.ScalarMeasurement], /) -> ScalarResult: ...
@overload
def to_schema(value: Ok[m.XYMeasurement], /) -> XYResult: ...
@overload
def to_schema(value: Ok[m.XYZMeasurement], /) -> XYZResult: ...
@overload
def to_schema(value: Err[m.Error], /) -> Err[Error]: ...
@overload
def to_schema(value: m.ScalarMeasurement, /) -> ScalarMeasurement: ...
@overload
def to_schema(value: m.XYMeasurement, /) -> XYMeasurement: ...
@overload
def to_schema(value: m.XYZMeasurement, /) -> XYZMeasurement: ...
@overload
def to_schema(value: m.Error, /) -> Error: ...


def to_schema(
    value: None
    | Ok[m.ScalarMeasurement]
    | Ok[m.XYMeasurement]
    | Ok[m.XYZMeasurement]
    | Err[m.Error]
    | m.ScalarMeasurement
    | m.XYMeasurement
    | m.XYZMeasurement
    | m.Error,
    /,
):
    match value:
        case None:
            return None
        case Ok(value):
            return Ok(to_schema(value))
        case Err(value):
            return Err(to_schema(value))
        case m.ScalarMeasurement(scalar, image):
            return ScalarMeasurement(
                # NOTE: Coerce to float here to avoid issues with np scalar types
                value=float(scalar),
                image_url=_image_url(image),
            )
        case m.XYMeasurement(xy, image):
            return XYMeasurement(
                value=xy,
                image_url=_image_url(image),
            )
        case m.XYZMeasurement(xyz, image):
            return XYZMeasurement(
                value=xyz,
                image_url=_image_url(image),
            )
        case m.Error() as error:
            return Error(
                message=error.message,
                error=CapturedException.create(error.error, stack_limit=5) if error.error else None,
                image_url=_image_url(error.image),
            )


def _image_url(image: m.ImageOrRef | None) -> str | None:
    match image:
        case ImageRef(url=url):
            return url
        case _:
            return None
