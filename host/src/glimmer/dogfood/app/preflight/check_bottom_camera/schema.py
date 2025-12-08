# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common.geometry import Vec3
from glimmer.common.schema import Schema
from glimmer.dogfood.app.common.jogger import JoggerXYZ
from glimmer.dogfood.app.preflight.common import measurement_schema
from glimmer.dogfood.app.preflight.common.image_service import IImageService

from . import model as m
from .service import CheckBottomCameraService
from .values import MeasureNozzleOptions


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

    initial_position: Vec3
    initial_pixels_per_mm: float

    position: Vec3
    pixels_per_mm: float

    options: MeasureNozzleOptions
    position_result: measurement_schema.XYMeasureResult | None
    pixels_per_mm_result: measurement_schema.ScalarMeasureResult | None

    was_skipped: bool

    @classmethod
    def from_model(cls, check: m.CheckBottomCamera, *, image_service: IImageService | None = None):
        return cls.model_construct(
            state=check.state,
            initial_position=check.initial_position,
            initial_pixels_per_mm=check.initial_pixels_per_mm,
            position=check.position,
            pixels_per_mm=check.pixels_per_mm,
            options=check.options,
            position_result=measurement_schema.to_schema(
                check.position_result,
                image_service=image_service,
            )
            if check.position_result is not None
            else None,
            pixels_per_mm_result=measurement_schema.to_schema(
                check.pixels_per_mm_result,
                image_service=image_service,
            )
            if check.pixels_per_mm_result is not None
            else None,
            was_skipped=check.was_skipped,
        )


State.model_rebuild()
CheckBottomCamera.model_rebuild()
