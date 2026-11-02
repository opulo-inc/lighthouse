# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Annotated, Final, Literal

from loglady import CapturedException
from pydantic import Field

from glimmer.common.geometry import Vec2
from glimmer.common.result import map_either
from glimmer.common.schema import Schema
from glimmer.dogfood.common import rpc

from . import core, photon, strip
from . import service as s


@rpc.controller(prefix="feeders")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    rpcsvc: Final[rpc.IService]
    svc: Final[s.Service]

    def __post_init__(self):
        def notify_feeders(feeders_list: Sequence[s.Feeder]):
            self.rpcsvc.notify("feeders", FeedersList.from_model(feeders_list))

        notify_feeders(self.svc.list())
        self.svc.on_changed(notify_feeders)

    @rpc.method
    async def list(self) -> FeedersList:
        return FeedersList.from_model(self.svc.list())


class UnknownFeeder(core.rpc.BaseFeeder, frozen=True):
    type: Literal["unknown"] = "unknown"

    @classmethod
    def from_model(cls, feeder: s.Feeder):
        return cls(
            name=feeder.name,
            part=feeder.part,
            position=feeder.position,
            rotation=feeder.rotation,
            is_enabled=feeder.is_enabled,
            is_configured=feeder.is_configured,
            validation_errors=feeder.validation_errors,
            is_confirmed=feeder.is_confirmed,
            is_exhausted=feeder.is_exhausted,
            last_feed_result=map_either(
                feeder.last_feed_result,
                lambda value: value,
                lambda error: CapturedException.create(error, stack_limit=5),
            ),
            is_ready=feeder.is_ready,
            initial_part_rotation=feeder.initial_part_rotation,
            nozzle=feeder.nozzle,
            rotation_in_tape=feeder.rotation_in_tape,
        )


class StripFeeder(core.rpc.BaseFeeder, frozen=True):
    type: Literal["strip"] = "strip"

    step_distance: Vec2 | None = None
    total: int = 0
    count: int = 0

    @classmethod
    def from_model(cls, feeder: strip.StripFeeder):
        return cls(
            step_distance=feeder.step_distance,
            total=feeder.total,
            count=feeder.count,
            **core.rpc.BaseFeeder.from_model_kwargs(feeder),
        )


# class DogtreatFeeder(BaseFeeder, frozen=True):
#     type: Literal["dogtreat"] = "dogtreat"

#     @classmethod
#     def from_model(cls, feeder: m.DogtreatFeeder):
#         return cls(
#             **BaseFeeder.from_model_kwargs(feeder),
#         )


# class TrayFeeder(BaseFeeder, frozen=True):
#     type: Literal["tray"] = "tray"

#     minor_step_distance: Vec2 | None = None
#     major_step_distance: Vec2 | None = None
#     stride: int = 0
#     total: int = 0
#     count: int = 0

#     @classmethod
#     def from_model(cls, feeder: feeders.TrayFeeder):
#         return cls(
#             minor_step_distance=feeder.minor_step_distance,
#             major_step_distance=feeder.major_step_distance,
#             stride=feeder.stride,
#             total=feeder.total,
#             count=feeder.count,
#             **BaseFeeder.from_model_kwargs(feeder),
#         )


type Feeder = Annotated[UnknownFeeder | photon.rpc.PhotonFeeder | StripFeeder, Field(discriminator="type")]


def feeder_from_model(feeder: s.Feeder) -> Feeder:
    match feeder:
        case photon.PhotonFeeder():
            return photon.rpc.PhotonFeeder.from_model(feeder)
        case strip.StripFeeder():
            return StripFeeder.from_model(feeder)
        # case feeders.DogtreatFeeder():
        #     return DogtreatFeeder.from_model(feeder)
        # case feeders.TrayFeeder():
        #     return TrayFeeder.from_model(feeder)
        case _:
            return UnknownFeeder.from_model(feeder)


class FeedersList(Schema, frozen=True):
    feeders: Sequence[Feeder] = Field(default_factory=list)

    @classmethod
    def from_model(cls, feeders: Sequence[s.Feeder]):
        return cls(feeders=[feeder_from_model(f) for f in feeders])
