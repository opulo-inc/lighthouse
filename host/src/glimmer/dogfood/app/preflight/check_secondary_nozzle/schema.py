# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common.geometry import Vec2, Vec3
from glimmer.common.schema import Schema
from glimmer.dogfood.app.common.jogger import JoggerXYZ
from glimmer.dogfood.app.preflight.common import measurement_schema
from glimmer.dogfood.app.preflight.common.image_service import IImageService

from . import model as m
from .service import CheckSecondaryNozzleService
from .values import MeasureNozzleOptions


class State(Schema, frozen=True):
    check: CheckSecondaryNozzle
    jogger: JoggerXYZ.Summary

    @classmethod
    def from_service(cls, service: CheckSecondaryNozzleService, *, image_service: IImageService | None = None):
        return cls.model_construct(
            check=CheckSecondaryNozzle.from_model(
                service.check,
                image_service=image_service,
            ),
            jogger=service.jogger.summary,
        )


class CheckSecondaryNozzle(Schema, frozen=True):
    state: m.State
    name: str
    reference_position: Vec3
    initial_offset: Vec2
    position: Vec2
    initial_position: Vec3
    options: MeasureNozzleOptions
    result: measurement_schema.XYMeasureResult | None
    offset: Vec2
    was_skipped: bool
    was_manual: bool

    @classmethod
    def from_model(cls, check: m.CheckSecondaryNozzle, *, image_service: IImageService | None = None):
        return cls.model_construct(
            state=check.state,
            name=check.name,
            reference_position=check.reference_position,
            initial_offset=check.initial_offset,
            initial_position=check.initial_position,
            position=check.position,
            offset=check.offset,
            options=check.options,
            was_skipped=check.was_skipped,
            was_manual=check.was_manual,
            result=measurement_schema.to_schema(
                check.result,
                image_service=image_service,
            ),
        )


State.model_rebuild()
CheckSecondaryNozzle.model_rebuild()
