# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Final, Literal, overload

from loglady import CapturedException

from glimmer.common.result import Result, map_either
from glimmer.common.schema import Schema
from glimmer.dogfood.app.feeders import core
from glimmer.dogfood.common import rpc

from . import service as s


@rpc.controller(prefix="feeders.photon")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    rpcsvc: Final[rpc.IService]
    svc: Final[s.Service]

    def __post_init__(self):
        def notify_feeders(feeders: Mapping[str, s.PhotonFeeder]):
            self.rpcsvc.notify(
                "feeders.photon",
                PhotonFeedersMap(feeders={feeder.name: PhotonFeeder.from_model(feeder) for feeder in feeders.values()}),
            )

        notify_feeders(self.svc.all())
        self.svc.on_changed(notify_feeders)

    @rpc.method
    async def all(self) -> PhotonFeedersMap:
        return PhotonFeedersMap(feeders={feeder.name: PhotonFeeder.from_model(feeder) for feeder in self.svc.list()})

    @rpc.method
    async def list(self) -> PhotonFeedersList:
        return PhotonFeedersList(feeders=[PhotonFeeder.from_model(feeder) for feeder in self.svc.list()])

    @rpc.method
    async def get(self, feeder_name: str) -> PhotonFeeder | None:
        if (feeder := self.svc.get(feeder_name)) is None:
            return None
        return PhotonFeeder.from_model(feeder)

    @rpc.method
    async def add(self, feeder_name: str) -> PhotonFeeder:
        return PhotonFeeder.from_model(
            self.svc.add(
                s.PhotonFeeder(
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
    def check_presence(self, feeder_name: str) -> PresenceResult:
        return presence_result_from_model(self.svc.check_presence(feeder_name))

    @rpc.method
    def check_presence_all(self) -> Mapping[str, Result[None, CapturedException]]:
        return {
            name: presence_result_from_model(
                result,
            )
            for name, result in self.svc.check_presence_all().items()
        }

    @rpc.method
    def confirm(self, feeder_name: str) -> Result[None, CapturedException]:
        return map_either(
            self.svc.confirm(feeder_name),
            lambda v: v,
            lambda err: CapturedException.create(err, stack_limit=5),
        )

    @rpc.method
    def feed(self, feeder_name: str, *, require_ready: bool = True) -> core.rpc.FeedResult:
        return core.rpc.feed_result_from_model(self.svc.feed(feeder_name, require_ready=require_ready))


type PresenceResult = Result[None, CapturedException]


@overload
def presence_result_from_model(presence_result: Result[None]) -> PresenceResult: ...


@overload
def presence_result_from_model(presence_result: None) -> None: ...


def presence_result_from_model(presence_result: Result[None] | None) -> PresenceResult | None:
    return map_either(
        presence_result,
        lambda value: value,
        lambda error: CapturedException.create(error, stack_limit=5),
    )


ConfigUpdates = s.ConfigUpdates


class PhotonFeeder(core.rpc.BaseFeeder, frozen=True):
    type: Literal["photon"] = "photon"

    address: int | None
    feed_distance_mm: int
    is_present: bool
    presence_result: PresenceResult | None = None

    @classmethod
    def from_model(cls, feeder: s.PhotonFeeder):
        return cls(
            address=feeder.address,
            feed_distance_mm=feeder.feed_distance_mm,
            is_present=feeder.is_present,
            presence_result=presence_result_from_model(feeder.presence_result),
            **core.rpc.BaseFeeder.from_model_kwargs(feeder),
        )


class PhotonFeedersList(Schema, frozen=True):
    feeders: Sequence[PhotonFeeder]


class PhotonFeedersMap(Schema, frozen=True):
    feeders: Mapping[str, PhotonFeeder]
