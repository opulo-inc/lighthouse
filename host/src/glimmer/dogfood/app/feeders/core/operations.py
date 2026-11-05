# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator, Iterable

from glimmer.common.geometry.angle import Angle
from glimmer.common.geometry.vec3 import Vec3
from glimmer.common.result import Err, Ok, Result
from glimmer.common.schema import Schema
from glimmer.dogfood.app.job.models import Part

from . import errors
from .model import BaseFeeder, FeedInfo, FeedResult


def reset_flags(feeder: BaseFeeder):
    feeder.is_confirmed = False
    feeder.is_exhausted = False
    feeder.last_feed_result = None
    feeder.validation_errors = None
    feeder.is_configured = False


def update_validation(feeder: BaseFeeder, fields: Iterable[tuple[str, str]]) -> Result[None]:
    msgs = list(validate_fields(feeder)) + list(fields)

    if msgs:
        feeder.validation_errors = dict(msgs)
        feeder.is_configured = False
        return Err(errors.InvalidConfigError(feeder.name, "validation failed"))

    feeder.validation_errors = None
    feeder.is_configured = True

    return Ok(None)


def validate_fields(feeder: BaseFeeder) -> Generator[tuple[str, str]]:
    if feeder.resolved_part is None:
        yield "part", "part does not exist"
    if feeder.part is None:
        yield "part", "part not set"
    if feeder.position is None:
        yield "position", "position not set"


class ConfigUpdates(Schema, frozen=True):
    is_enabled: bool | None = None

    position: Vec3 | None = None
    rotation: Angle | None = None

    part: str | None = None
    """NOTE: If this field is changed, the fields below will be ignored"""

    rotation_in_tape: Angle | None = None
    nozzle: str | None = None


def set_config(feeder: BaseFeeder, updates: ConfigUpdates):
    feeder.is_confirmed = False

    if updates.position is not None:
        feeder.position = updates.position
    if updates.rotation is not None:
        feeder.rotation = updates.rotation
    if updates.is_enabled is not None:
        feeder.is_enabled = updates.is_enabled


def set_part_config(feeder: BaseFeeder, updates: ConfigUpdates) -> Part | None:
    """Updates fields on the part configuration of the feeder.

    Returns `Part` if the part configuration was updated, otherwise `None`.
    """
    # NOTE: Because `ConfigUpdates` has both the part field and fields that change part configuration, we need
    # to handle changes carefully to avoid unintentionally applying old part options to a new part.
    # Specifcally, the client shows a *single* form to the user with both the part and the editable part
    # options. When the user changes the part, the client gathers *all* the form data and send sit over. This
    # includes the old part's options. This can lead to unintended application of old part options to the new
    # part. So if the part changed, we ignore the part-related fields.
    # NOTE: This is a little messy since it modifies something owned by job

    if updates.part is not None and updates.part != feeder.part:
        feeder.part = updates.part
        return None

    if (part := feeder.resolved_part) is None:
        return None

    if updates.rotation_in_tape is not None:
        part.rotation_in_tape = updates.rotation_in_tape
    if updates.nozzle is not None:
        part.nozzle = updates.nozzle

    return part


def start_feed(feeder: BaseFeeder, *, require_ready: bool = True) -> Result[None]:
    if not feeder.is_configured:
        feeder.last_feed_result = Err(errors.InvalidConfigError(feeder_name=feeder.name))
        return feeder.last_feed_result

    if require_ready and not feeder.is_ready:
        feeder.last_feed_result = Err(errors.NotReadyError(feeder_name=feeder.name))
        return feeder.last_feed_result

    feeder.last_feed_result = None

    return Ok(None)


def finish_feed(feeder: BaseFeeder, result: FeedResult) -> FeedResult:
    feeder.last_feed_result = result
    return result


def make_feed_info(feeder: BaseFeeder, *, pick_position: Vec3, initial_rotation: Angle):
    return FeedInfo(
        feeder_type=feeder.type,
        feeder_name=feeder.name,
        part=feeder.part or "unknown",
        nozzle=feeder.nozzle,
        pick_position=pick_position,
        initial_rotation=initial_rotation,
    )
