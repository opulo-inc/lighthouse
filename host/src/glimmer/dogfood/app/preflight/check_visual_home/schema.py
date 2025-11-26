# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common.geometry import Vec2
from glimmer.dogfood.app.common.jogger import JoggerXY
from glimmer.dogfood.app.preflight.common import measurement_schema
from glimmer.dogfood.app.preflight.common.image_service import IImageService
from glimmer.dogfood.framework import Schema

from . import model as m
from .service import CheckVisualHomeService
from .values import MeasureOptions


class State(Schema, frozen=True):
    check: CheckVisualHome
    jogger: JoggerXY.Summary

    @classmethod
    def from_service(cls, service: CheckVisualHomeService, *, image_service: IImageService | None = None):
        return cls.model_construct(
            check=CheckVisualHome.from_model(
                service.check,
                image_service=image_service,
            ),
            jogger=service.jogger.summary,
        )


class CheckVisualHome(Schema, frozen=True):
    state: m.State
    rough_xy: Vec2 | None
    xy: Vec2 | None
    options: MeasureOptions
    result: measurement_schema.MeasureResult | None
    is_optional: bool
    was_skipped: bool
    was_manual: bool

    @classmethod
    def from_model(cls, check: m.CheckVisualHome, *, image_service: IImageService | None = None):
        return cls.model_construct(
            state=check.state,
            rough_xy=check.rough_xy,
            xy=check.xy,
            options=check.options,
            result=measurement_schema.create_result(
                check.result,
                image_service=image_service,
            ),
            is_optional=check.is_optional,
            was_skipped=check.was_skipped,
            was_manual=check.was_manual,
        )


State.model_rebuild()
CheckVisualHome.model_rebuild()
