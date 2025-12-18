# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common.geometry import Vec3
from glimmer.common.schema import Schema
from glimmer.dogfood.app.common.image_publisher import IImagePublisher
from glimmer.dogfood.app.preflight.common import measurement_schema

from . import model as m
from .values import MeasureNozzleOptions


class CheckSecondaryNozzle(Schema, frozen=True):
    state: m.State
    name: str
    reference_position: Vec3
    initial_offset: Vec3
    position: Vec3
    initial_position: Vec3
    options: MeasureNozzleOptions
    result: measurement_schema.XYMeasureResult | None
    offset: Vec3
    was_manual: bool

    was_started: bool
    was_completed: bool
    was_skipped: bool
    was_cancelled: bool
    is_done: bool

    @classmethod
    def from_model(cls, check: m.CheckSecondaryNozzle, *, image_publisher: IImagePublisher | None = None):
        return cls.model_construct(
            state=check.state,
            name=check.name,
            reference_position=check.reference_position,
            initial_offset=check.initial_offset,
            initial_position=check.initial_position,
            position=check.position,
            offset=check.offset,
            options=check.options,
            was_manual=check.was_manual,
            result=measurement_schema.to_schema(
                check.result,
                image_publisher=image_publisher,
            ),
            was_started=check.was_started,
            was_completed=check.was_completed,
            was_skipped=check.was_skipped,
            was_cancelled=check.was_cancelled,
            is_done=check.is_done,
        )


CheckSecondaryNozzle.model_rebuild()
