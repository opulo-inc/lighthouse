# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Annotated, Any, Final, Literal

from pydantic import Field

from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.common.schema import Schema
from glimmer.dogfood.app import feeders
from glimmer.dogfood.app.job import models as m
from glimmer.dogfood.app.service_context import IServiceContext
from glimmer.dogfood.common import rpc

from . import service
from .service import IReadOnlyService, Service


@rpc.controller(prefix="job")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    ctx: Final[IServiceContext[Service]]
    ro_ctx: Final[IServiceContext[IReadOnlyService]]

    @rpc.notifier
    def changed(self, notify):
        with self.ro_ctx() as svc:
            notify(FeedersList.from_model(svc.list()))

            def handle_changed(feeders: Sequence[service.Feeder]):
                notify(FeedersList.from_model(svc.list()))

            return svc.on_changed(handle_changed)

    @rpc.method
    async def get(self) -> FeedersList:
        with self.ro_ctx() as svc:
            return FeedersList.from_model(svc.list())


class BaseFeeder(Schema, frozen=True):
    name: str
    part: str | None
    position: Vec3 | None
    rotation: Angle
    nozzle: str
    rotation_in_tape: Angle
    is_enabled: bool
    is_initialized: bool
    is_confirmed: bool
    has_valid_config: bool
    is_ready_for_preflight: bool
    is_ready_for_flight: bool

    @classmethod
    def from_model_kwargs(cls, feeder: feeders.Feeder) -> Mapping[str, Any]:
        return dict(
            name=feeder.name,
            part=feeder.part,
            position=feeder.position,
            rotation=feeder.rotation,
            nozzle=feeder.nozzle,
            rotation_in_tape=feeder.rotation_in_tape,
            is_enabled=feeder.is_enabled,
            # is_initialized=feeder.is_initialized,
            is_confirmed=feeder.is_confirmed,
            # has_valid_config=feeder.has_valid_config,
            # is_ready_for_preflight=feeder.is_ready_for_preflight,
            # is_ready_for_flight=feeder.is_ready_for_flight,
        )


class UnknownFeeder(BaseFeeder, frozen=True):
    type: Literal["unknown"] = "unknown"

    @classmethod
    def from_model(cls, feeder: feeders.Feeder):
        return cls(
            **BaseFeeder.from_model_kwargs(feeder),
        )


class DogtreatFeeder(BaseFeeder, frozen=True):
    type: Literal["dogtreat"] = "dogtreat"

    @classmethod
    def from_model(cls, feeder: m.DogtreatFeeder):
        return cls(
            **BaseFeeder.from_model_kwargs(feeder),
        )


class PhotonFeeder(BaseFeeder, frozen=True):
    type: Literal["photon"] = "photon"
    address: int | None
    feed_distance_mm: int

    @classmethod
    def from_model(cls, feeder: feeders.PhotonFeeder):
        return cls(
            address=feeder.address,
            feed_distance_mm=feeder.feed_distance_mm,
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


class TrayFeeder(BaseFeeder, frozen=True):
    type: Literal["tray"] = "tray"

    minor_step_distance: Vec2 | None = None
    major_step_distance: Vec2 | None = None
    stride: int = 0
    total: int = 0
    count: int = 0

    @classmethod
    def from_model(cls, feeder: feeders.TrayFeeder):
        return cls(
            minor_step_distance=feeder.minor_step_distance,
            major_step_distance=feeder.major_step_distance,
            stride=feeder.stride,
            total=feeder.total,
            count=feeder.count,
            **BaseFeeder.from_model_kwargs(feeder),
        )


type Feeder = Annotated[
    UnknownFeeder | PhotonFeeder | DogtreatFeeder | StripFeeder | TrayFeeder, Field(discriminator="type")
]


def feeder_from_model(feeder: feeders.Feeder) -> Feeder:
    match feeder:
        case feeders.PhotonFeeder():
            return PhotonFeeder.from_model(feeder)
        # case feeders.DogtreatFeeder():
        #     return DogtreatFeeder.from_model(feeder)
        case feeders.StripFeeder():
            return StripFeeder.from_model(feeder)
        # case feeders.TrayFeeder():
        #     return TrayFeeder.from_model(feeder)
        case _:
            return UnknownFeeder.from_model(feeder)


class FeedersList(Schema, frozen=True):
    feeders: Sequence[Feeder] = Field(default_factory=list)

    @classmethod
    def from_model(cls, feeders: Sequence[feeders.Feeder]):
        return cls(feeders=[feeder_from_model(f) for f in feeders])
