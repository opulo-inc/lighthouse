# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Final, Literal

from glimmer.common.geometry.vec2 import Vec2
from glimmer.common.schema import Schema
from glimmer.dogfood.app.feeders import core
from glimmer.dogfood.common import rpc

from . import service as s


@rpc.controller(prefix="feeders.strip")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    rpcsvc: Final[rpc.IService]
    svc: Final[s.Service]

    def __post_init__(self):
        def notify_feeders(feeders: Mapping[str, s.StripFeeder]):
            self.rpcsvc.notify(
                "feeders.strip", {feeder.name: StripFeeder.from_model(feeder) for feeder in feeders.values()}
            )

        notify_feeders(self.svc.all())
        self.svc.on_changed(notify_feeders)

    @rpc.method
    async def list(self) -> StripFeedersList:
        return StripFeedersList(feeders=[StripFeeder.from_model(feeder) for feeder in self.svc.list()])

    @rpc.method
    def set_enabled(self, *, feeder_name: str, enabled: bool):
        self.svc.set_enabled(feeder_name, enabled=enabled)

    @rpc.method
    def set_part(self, feeder_name: str, part_name: str | None):
        self.svc.set_part(feeder_name, part_name)

    @rpc.method
    def set_config(self, feeder_name: str, updates: s.ConfigUpdates):
        self.svc.set_config(feeder_name, updates)

    @rpc.method
    def feed(self, feeder_name: str) -> core.rpc.FeedResult:
        return core.rpc.feed_result_from_model(self.svc.feed(feeder_name))


class StripFeeder(core.rpc.BaseFeeder, frozen=True):
    type: Literal["strip"] = "strip"

    step_distance: Vec2 | None = None
    total: int = 0
    count: int = 0

    @classmethod
    def from_model(cls, feeder: s.StripFeeder):
        return cls(
            step_distance=feeder.step_distance,
            total=feeder.total,
            count=feeder.count,
            **core.rpc.BaseFeeder.from_model_kwargs(feeder),
        )


class StripFeedersList(Schema, frozen=True):
    feeders: Sequence[StripFeeder]


class StripFeedersMap(Schema, frozen=True):
    feeders: Mapping[str, StripFeeder]
