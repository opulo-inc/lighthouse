# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Final, Literal

from loglady import CapturedException

from glimmer.common.geometry.vec2 import Vec2
from glimmer.common.result import Result, map_either
from glimmer.common.schema import Schema
from glimmer.dogfood.app.feeders import core
from glimmer.dogfood.common import rpc

from . import service as s

ConfigUpdates = s.ConfigUpdates


@rpc.controller(prefix="feeders.strip")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    rpcsvc: Final[rpc.IService]
    svc: Final[s.Service]

    def __post_init__(self):
        def notify_feeders(feeders: Mapping[str, s.StripFeeder]):
            self.rpcsvc.notify(
                "feeders.strip",
                StripFeedersMap(feeders={feeder.name: StripFeeder.from_model(feeder) for feeder in feeders.values()}),
            )

        notify_feeders(self.svc.all())
        self.svc.on_changed(notify_feeders)

    @rpc.method
    async def all(self) -> StripFeedersMap:
        return StripFeedersMap(feeders={feeder.name: StripFeeder.from_model(feeder) for feeder in self.svc.list()})

    @rpc.method
    async def list(self) -> StripFeedersList:
        return StripFeedersList(feeders=[StripFeeder.from_model(feeder) for feeder in self.svc.list()])

    @rpc.method
    async def get(self, feeder_name: str) -> StripFeeder | None:
        if (feeder := self.svc.get(feeder_name)) is None:
            return None
        return StripFeeder.from_model(feeder)

    @rpc.method
    async def add(self, feeder_name: str) -> StripFeeder:
        return StripFeeder.from_model(
            self.svc.add(
                s.StripFeeder(
                    name=feeder_name,
                )
            )
        )

    @rpc.method
    async def remove(self, feeder_name: str) -> None:
        self.svc.remove(feeder_name)

    @rpc.method
    def set_config(self, feeder_name: str, updates: s.ConfigUpdates):
        self.svc.set_config(feeder_name, updates)

    @rpc.method
    def confirm(self, feeder_name: str) -> Result[None, CapturedException]:
        return map_either(
            self.svc.confirm(feeder_name),
            lambda v: v,
            lambda err: CapturedException.create(err, stack_limit=5),
        )

    @rpc.method
    def feed(self, feeder_name: str) -> core.rpc.FeedResult:
        return core.rpc.feed_result_from_model(self.svc.feed(feeder_name))


class StripFeeder(core.rpc.BaseFeeder, frozen=True):
    type: Literal["strip"] = "strip"

    mode: Literal["strip", "tray"] = "strip"
    step_distance: Vec2 | None = None
    major_step_distance: Vec2 | None = None
    stride: int = 0
    total: int = 0
    count: int = 0

    @classmethod
    def from_model(cls, feeder: s.StripFeeder):
        return cls(
            mode=feeder.mode,
            step_distance=feeder.step_distance,
            major_step_distance=feeder.major_step_distance,
            stride=feeder.stride,
            total=feeder.total,
            count=feeder.count,
            **core.rpc.BaseFeeder.from_model_kwargs(feeder),
        )


class StripFeedersList(Schema, frozen=True):
    feeders: Sequence[StripFeeder]


class StripFeedersMap(Schema, frozen=True):
    feeders: Mapping[str, StripFeeder]
