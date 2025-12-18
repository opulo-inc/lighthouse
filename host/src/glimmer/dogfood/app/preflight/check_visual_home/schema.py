# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common.geometry import Vec2
from glimmer.common.schema import Schema
from glimmer.dogfood.app.common.image_publisher import IImagePublisher
from glimmer.dogfood.app.preflight.common import measurement_schema

from . import model as m
from .values import MeasureFiducialOptions


class CheckVisualHome(Schema, frozen=True):
    state: m.State
    initial_position: Vec2 | None
    measured_position: Vec2 | None
    position: Vec2 | None
    options: MeasureFiducialOptions
    result: measurement_schema.XYMeasureResult | None
    is_optional: bool
    was_manual: bool

    was_started: bool
    was_completed: bool
    was_skipped: bool
    was_cancelled: bool
    is_done: bool

    @classmethod
    def from_model(cls, check: m.CheckVisualHome, *, image_publisher: IImagePublisher | None = None):
        return cls.model_construct(
            state=check.state,
            initial_position=check.initial_position,
            measured_position=check.measured_position,
            position=check.position,
            options=check.options,
            result=measurement_schema.to_schema(
                check.result,
                image_publisher=image_publisher,
            ),
            is_optional=check.is_optional,
            was_manual=check.was_manual,
            was_started=check.was_started,
            was_completed=check.was_completed,
            was_skipped=check.was_skipped,
            was_cancelled=check.was_cancelled,
            is_done=check.is_done,
        )


CheckVisualHome.model_rebuild()
