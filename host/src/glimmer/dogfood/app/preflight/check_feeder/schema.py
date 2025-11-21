# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pydantic import BaseModel

from glimmer.common.geometry import Angle, Vec3
from glimmer.dogfood.app.common.jogger.jogger import JoggerXYZ

from . import model as m
from .service import CheckFeederService


class Schema(
    BaseModel,
    extra="allow",
    frozen=True,
):
    pass


class State(Schema, frozen=True):
    feeder: CheckFeeder
    jogger: JoggerXYZ.Summary

    @classmethod
    def from_service(cls, service: CheckFeederService):
        return cls.model_construct(
            feeder=CheckFeeder.from_model(
                service.check_feeder,
            ),
            jogger=service.jogger.summary,
        )


class CheckFeeder(Schema, frozen=True):
    state: m.State

    name: str
    part: str
    nozzle: str
    pick_xyz: Vec3 | None
    feed_distance_mm: float
    rotation_in_tape: Angle
    photon_address: int | None

    is_present: bool
    is_confirmed: bool
    is_optional: bool

    @classmethod
    def from_model(cls, check_feeder: m.CheckFeeder):
        return cls.model_construct(
            state=check_feeder.state,
            name=check_feeder.feeder.name,
            nozzle=check_feeder.feeder.nozzle,
            part=check_feeder.feeder.part,
            pick_xyz=check_feeder.feeder.pick_xyz,
            rotation_in_tape=check_feeder.feeder.rotation_in_tape,
            feed_distance_mm=check_feeder.feeder.feed_distance_mm,
            photon_address=check_feeder.feeder.photon_address,
            is_present=check_feeder.is_present,
            is_confirmed=check_feeder.is_confirmed,
            is_optional=check_feeder.is_optional,
        )


State.model_rebuild()
CheckFeeder.model_rebuild()
