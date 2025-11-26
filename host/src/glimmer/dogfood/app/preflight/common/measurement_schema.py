# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import overload

from loglady import CapturedException

from glimmer.common.geometry import Vec2
from glimmer.dogfood.app.preflight.common.image_service import NULL_IMAGE_SERVICE, IImageService
from glimmer.dogfood.framework import result, schema

from . import measurement as m


class Measurement(schema.Schema, frozen=True):
    position: Vec2
    image: str | None = None


class MeasureError(schema.Err, frozen=True):
    message: str
    image: str | None = None


type MeasureResult = schema.Result[Measurement, MeasureError]


@overload
def create_result(r: m.MeasureResult, *, image_service: IImageService | None) -> MeasureResult: ...
@overload
def create_result(r: m.MeasureResult | None, *, image_service: IImageService | None) -> MeasureResult | None: ...


def create_result(r: m.MeasureResult | None, *, image_service: IImageService | None) -> MeasureResult | None:
    image_service = image_service or NULL_IMAGE_SERVICE

    match r:
        case None:
            return None
        case result.Ok(value):
            return schema.Ok(
                value=Measurement(
                    position=value.position,
                    image=image_service.publish_image(value.image),
                )
            )
        case result.Err(err):
            return MeasureError(
                message=err.message,
                error=CapturedException.create(err, stack_limit=5),
                image=image_service.publish_image(err.image),
            )
