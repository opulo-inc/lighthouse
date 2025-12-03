# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common.geometry import Vec2
from glimmer.common.schema import Schema
from glimmer.dogfood.app.common.jogger import JoggerXY
from glimmer.dogfood.app.preflight.common import measurement_schema
from glimmer.dogfood.app.preflight.common.image_service import IImageService

from . import model as m
from .service import CheckFiducialService
from .values import MeasureFiducialOptions


class State(Schema, frozen=True):
    check: CheckFiducial
    jogger: JoggerXY.Summary

    @classmethod
    def from_service(cls, service: CheckFiducialService, *, image_service: IImageService | None = None):
        return cls.model_construct(
            check=CheckFiducial.from_model(
                service.check,
                image_service=image_service,
            ),
            jogger=service.jogger.summary,
        )


class CheckFiducial(Schema, frozen=True):
    name: str
    board_name: str
    board_position: Vec2

    state: m.State
    initial_position: Vec2 | None
    position: Vec2 | None
    options: MeasureFiducialOptions
    result: measurement_schema.XYMeasureResult | None
    is_optional: bool
    was_skipped: bool
    was_manual: bool

    @classmethod
    def from_model(cls, check: m.CheckFiducial, *, image_service: IImageService | None = None):
        return cls.model_construct(
            name=check.fiducial.name,
            board_name=check.fiducial.board.name,
            board_position=check.fiducial.position,
            state=check.state,
            initial_position=check.initial_position,
            position=check.position,
            options=check.options,
            result=measurement_schema.to_schema(
                check.result,
                image_service=image_service,
            ),
            is_optional=check.is_optional,
            was_skipped=check.was_skipped,
            was_manual=check.was_manual,
        )


State.model_rebuild()
CheckFiducial.model_rebuild()
