# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

from pydantic import Field

from glimmer.common.geometry import Angle, Vec3
from glimmer.common.schema import Schema
from glimmer.dogfood.common import rpc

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


class Feeder(Schema, frozen=True):
    type: str
    name: str
    part: str | None = None
    position: Vec3 | None = None
    rotation: Angle
    is_enabled: bool = False
    is_configured: bool = False
    is_confirmed: bool = False
    is_exhausted: bool = False
    is_ready: bool = False
    nozzle: str

    @classmethod
    def from_model(cls, feeder: s.Feeder):
        return cls(
            type=feeder.type,
            name=feeder.name,
            part=feeder.part,
            position=feeder.position,
            rotation=feeder.rotation,
            is_enabled=feeder.is_enabled,
            is_configured=feeder.is_configured,
            is_confirmed=feeder.is_confirmed,
            is_exhausted=feeder.is_exhausted,
            is_ready=feeder.is_ready,
            nozzle=feeder.nozzle,
        )


class FeedersList(Schema, frozen=True):
    feeders: Sequence[Feeder] = Field(default_factory=list)

    @classmethod
    def from_model(cls, feeders: Sequence[s.Feeder]):
        return cls(feeders=[Feeder.from_model(f) for f in feeders])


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
