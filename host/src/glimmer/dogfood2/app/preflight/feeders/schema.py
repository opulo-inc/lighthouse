# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence

from glimmer.common.geometry import Angle, Vec3
from glimmer.common.schema import Schema

from . import model as m


class Check(Schema, frozen=True):
    state: m.State
    current_feeder: str | None
    feeders: Sequence[FeederCheck]
    is_optional: bool
    is_all_feeders_done: bool
    is_ready_for_flight: bool

    was_started: bool
    was_completed: bool
    was_skipped: bool
    was_cancelled: bool
    is_done: bool

    @classmethod
    def from_model(cls, check: m.Check):
        return cls(
            state=check.state,
            current_feeder=check.current_feeder.name if check.current_feeder else None,
            feeders=[FeederCheck.from_model(feeder_) for feeder_ in check.feeders],
            is_optional=check.is_optional,
            is_all_feeders_done=check.is_all_feeders_done,
            is_ready_for_flight=check.is_ready_for_flight,
            was_started=check.was_started,
            was_completed=check.was_completed,
            was_skipped=check.was_skipped,
            was_cancelled=check.was_cancelled,
            is_done=check.is_done,
        )


class FeederCheck(Schema, frozen=True):
    state: m.FeederState

    name: str
    part: str | None
    nozzle: str
    pick_position: Vec3 | None
    feed_distance_mm: float
    rotation_in_tape: Angle
    photon_address: int | None

    is_present: bool
    is_confirmed: bool
    is_optional: bool

    was_started: bool
    was_completed: bool
    was_skipped: bool
    was_cancelled: bool
    is_done: bool

    @classmethod
    def from_model(cls, check: m.FeederCheck):
        return cls(
            state=check.state,
            name=check.feeder.name,
            nozzle=check.feeder.nozzle,
            part=check.feeder.part,
            pick_position=check.feeder.pick_position,
            rotation_in_tape=check.feeder.rotation_in_tape,
            feed_distance_mm=check.feeder.feed_distance_mm,
            photon_address=check.feeder.photon_address,
            is_present=check.is_present,
            is_confirmed=check.is_confirmed,
            is_optional=check.is_optional,
            was_started=check.was_started,
            was_completed=check.was_completed,
            was_skipped=check.was_skipped,
            was_cancelled=check.was_cancelled,
            is_done=check.is_done,
        )


FeederCheck.model_rebuild()
Check.model_rebuild()
