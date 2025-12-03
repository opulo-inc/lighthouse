# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common.geometry import Angle, Vec3
from glimmer.common.schema import Schema
from glimmer.dogfood.app.common.jogger.jogger import JoggerXYZ

from . import model as m
from .service import CheckFeederService


class State(Schema, frozen=True):
    check: CheckFeeder
    jogger: JoggerXYZ.Summary

    @classmethod
    def from_service(cls, service: CheckFeederService):
        return cls.model_construct(
            check=CheckFeeder.from_model(
                service.check,
            ),
            jogger=service.jogger.summary,
        )


class CheckFeeder(Schema, frozen=True):
    state: m.State

    name: str
    part: str
    nozzle: str
    pick_position: Vec3 | None
    feed_distance_mm: float
    rotation_in_tape: Angle
    photon_address: int | None

    is_present: bool
    is_confirmed: bool
    is_optional: bool

    @classmethod
    def from_model(cls, check: m.CheckFeeder):
        return cls.model_construct(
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
        )


State.model_rebuild()
CheckFeeder.model_rebuild()
