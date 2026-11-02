# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, overload

from loglady import CapturedException

from glimmer.common.geometry import Angle, Vec3
from glimmer.common.result import Result, map_either
from glimmer.common.schema import Schema

from . import model as m
from .model import FeedInfo

type FeedResult = Result[FeedInfo, CapturedException]


@overload
def feed_result_from_model(feed_result: m.FeedResult) -> FeedResult: ...


@overload
def feed_result_from_model(feed_result: None) -> None: ...


def feed_result_from_model(feed_result: m.FeedResult | None) -> FeedResult | None:
    return map_either(
        feed_result,
        lambda value: value,
        lambda error: CapturedException.create(error, stack_limit=5),
    )


class BaseFeeder(Schema, frozen=True):
    type: str
    name: str
    part: str | None
    position: Vec3 | None
    rotation: Angle

    is_enabled: bool
    is_configured: bool
    validation_errors: Mapping[str, str] | None

    is_confirmed: bool
    is_exhausted: bool

    last_feed_result: FeedResult | None

    is_ready: bool
    initial_part_rotation: Angle
    nozzle: str
    rotation_in_tape: Angle

    @classmethod
    def from_model_kwargs(cls, feeder: m.BaseFeeder) -> dict[str, Any]:
        return dict(
            name=feeder.name,
            part=feeder.part,
            position=feeder.position,
            rotation=feeder.rotation,
            is_enabled=feeder.is_enabled,
            is_configured=feeder.is_configured,
            validation_errors=feeder.validation_errors,
            is_confirmed=feeder.is_confirmed,
            is_exhausted=feeder.is_exhausted,
            last_feed_result=feed_result_from_model(feeder.last_feed_result),
            is_ready=feeder.is_ready,
            initial_part_rotation=feeder.initial_part_rotation,
            nozzle=feeder.nozzle,
            rotation_in_tape=feeder.rotation_in_tape,
        )
