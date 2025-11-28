# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from loglady import CapturedException

from glimmer.common.geometry import Vec2
from glimmer.common.result import Result, map_either
from glimmer.common.schema import Schema
from glimmer.dogfood.app.preflight.common.image_service import NULL_IMAGE_SERVICE, IImageService

from . import measurement as m


class Measurement(Schema, frozen=True):
    position: Vec2
    image: str | None = None

    @classmethod
    def create(cls, measurement: m.Measurement, *, image_service: IImageService | None = None):
        return cls.model_construct(
            position=measurement.position,
            image=image_service.publish_image(measurement.image) if image_service else None,
        )


class MeasureError(Schema, frozen=True):
    message: str
    image: str | None = None
    error: CapturedException | None = None

    @classmethod
    def create(cls, error: m.MeasureError, *, image_service: IImageService | None = None):
        return cls.model_construct(
            message=error.message,
            error=CapturedException.create(error.error, stack_limit=5) if error.error else None,
            image=image_service.publish_image(error.image) if image_service else None,
        )


type MeasureResult = Result[Measurement, MeasureError]


def to_schema(r: m.MeasureResult | None, *, image_service: IImageService | None = None) -> MeasureResult | None:
    image_service = image_service or NULL_IMAGE_SERVICE
    if r is None:
        return None

    return map_either(
        r,
        lambda value: Measurement.create(
            value,
            image_service=image_service,
        ),
        lambda error: MeasureError.create(
            error,
            image_service=image_service,
        ),
    )
