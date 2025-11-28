# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import overload

from loglady import CapturedException

from glimmer.common.geometry import Vec3
from glimmer.dogfood.app.common.jogger import JoggerXYZ
from glimmer.dogfood.app.preflight.common import measurement_schema
from glimmer.dogfood.app.preflight.common.image_service import NULL_IMAGE_SERVICE, IImageService
from glimmer.dogfood.framework import Schema
from glimmer.dogfood.framework import schema as framework_schema
from glimmer.dogfood.framework.result import Err, Ok

from . import model as m
from . import values as v
from .service import CheckBottomCameraService


class State(Schema, frozen=True):
    check: CheckBottomCamera
    jogger: JoggerXYZ.Summary

    @classmethod
    def from_service(cls, service: CheckBottomCameraService, *, image_service: IImageService | None = None):
        return cls.model_construct(
            check=CheckBottomCamera.from_model(
                service.check,
                image_service=image_service,
            ),
            jogger=service.jogger.summary,
        )


class CheckBottomCamera(Schema, frozen=True):
    state: m.State

    position: Vec3
    pixels_per_mm: float

    options: v.MeasureOptions
    position_result: measurement_schema.MeasureResult | None
    pixels_per_mm_result: MeasurePixelsPerMMResult | None

    was_skipped: bool

    @classmethod
    def from_model(cls, check: m.CheckBottomCamera, *, image_service: IImageService | None = None):
        return cls.model_construct(
            state=check.state,
            pixels_per_mm=check.pixels_per_mm,
            position=check.position,
            options=check.options,
            position_result=measurement_schema.create_result(
                check.position_result,
                image_service=image_service,
            ),
            pixels_per_mm_result=create_pixels_per_mm_result(
                check.pixels_per_mm_result,
                image_service=image_service,
            ),
            was_skipped=check.was_skipped,
        )


# TODO: This is messy!


class PixelsPerMMMeasurement(Schema, frozen=True):
    pixels_per_mm: float
    image: str | None = None


type MeasurePixelsPerMMResult = framework_schema.Result[PixelsPerMMMeasurement, measurement_schema.MeasureError]


@overload
def create_pixels_per_mm_result(
    r: v.MeasurePixelsPerMMResult, *, image_service: IImageService | None
) -> MeasurePixelsPerMMResult: ...
@overload
def create_pixels_per_mm_result(
    r: v.MeasurePixelsPerMMResult | None, *, image_service: IImageService | None
) -> MeasurePixelsPerMMResult | None: ...


def create_pixels_per_mm_result(
    r: v.MeasurePixelsPerMMResult | None, *, image_service: IImageService | None
) -> MeasurePixelsPerMMResult | None:
    image_service = image_service or NULL_IMAGE_SERVICE

    match r:
        case None:
            return None
        case Ok(value):
            return framework_schema.Ok(
                value=PixelsPerMMMeasurement(
                    pixels_per_mm=value.pixels_per_mm,
                    image=image_service.publish_image(value.image),
                )
            )
        case Err(err):
            return measurement_schema.MeasureError(
                message=err.message,
                error=CapturedException.create(err, stack_limit=5),
                image=image_service.publish_image(err.image),
            )


State.model_rebuild()
CheckBottomCamera.model_rebuild()
PixelsPerMMMeasurement.model_rebuild()
