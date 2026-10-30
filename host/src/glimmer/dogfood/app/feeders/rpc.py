# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Annotated, Any, Final, Literal

from loglady import CapturedException
from pydantic import Field

from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.common.result import Result, map_either
from glimmer.common.schema import Schema
from glimmer.dogfood.app import feeders
from glimmer.dogfood.common import rpc

from . import core, service
from .service import Service


@rpc.controller(prefix="feeders")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    rpcsvc: Final[rpc.IService]
    svc: Final[Service]

    def __post_init__(self):
        def notify_feeders(feeders_list: Sequence[service.Feeder]):
            self.rpcsvc.notify("feeders", FeedersList.from_model(feeders_list))

        notify_feeders(self.svc.list())
        self.svc.on_changed(notify_feeders)

    @rpc.method
    async def list(self) -> FeedersList:
        return FeedersList.from_model(self.svc.list())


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

    last_feed_result: Result[core.FeedInfo, CapturedException] | None

    is_ready: bool
    initial_part_rotation: Angle
    nozzle: str
    rotation_in_tape: Angle

    @classmethod
    def from_model_kwargs(cls, feeder: feeders.Feeder) -> dict[str, Any]:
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


class UnknownFeeder(BaseFeeder, frozen=True):
    type: Literal["unknown"] = "unknown"

    @classmethod
    def from_model(cls, feeder: feeders.Feeder):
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


class PhotonFeeder(BaseFeeder, frozen=True):
    type: Literal["photon"] = "photon"

    address: int | None
    feed_distance_mm: int
    is_present: bool
    presence_result: Result[None, CapturedException] | None = None

    @classmethod
    def from_model(cls, feeder: feeders.PhotonFeeder):
        return cls(
            address=feeder.address,
            feed_distance_mm=feeder.feed_distance_mm,
            is_present=feeder.is_present,
            presence_result=map_either(
                feeder.presence_result,
                lambda value: value,
                lambda error: CapturedException.create(error, stack_limit=5),
            ),
            **BaseFeeder.from_model_kwargs(feeder),
        )


class StripFeeder(BaseFeeder, frozen=True):
    type: Literal["strip"] = "strip"

    step_distance: Vec2 | None = None
    total: int = 0
    count: int = 0

    @classmethod
    def from_model(cls, feeder: feeders.StripFeeder):
        return cls(
            step_distance=feeder.step_distance,
            total=feeder.total,
            count=feeder.count,
            **BaseFeeder.from_model_kwargs(feeder),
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


type Feeder = Annotated[UnknownFeeder | PhotonFeeder | StripFeeder, Field(discriminator="type")]


def feeder_from_model(feeder: feeders.Feeder) -> Feeder:
    match feeder:
        case feeders.PhotonFeeder():
            return PhotonFeeder.from_model(feeder)
        case feeders.StripFeeder():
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
    def from_model(cls, feeders: Sequence[feeders.Feeder]):
        return cls(feeders=[feeder_from_model(f) for f in feeders])
