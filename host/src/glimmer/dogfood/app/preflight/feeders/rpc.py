# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Sequence
from contextlib import suppress
from dataclasses import dataclass
from typing import Final

from glimmer.common.event_stream import stream
from glimmer.common.geometry import Angle, Vec3
from glimmer.common.schema import Schema
from glimmer.dogfood.app.preflight.check import Outcome, SavedEvent
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.store import NotFoundError

from . import model as m
from .service import FeederService, Service


def create_controllers(
    *,
    create_service: Callable[[], Service],
):
    yield Controller(
        create_service=create_service,
    )
    yield FeederController(
        create_service=create_service,
    )


@rpc.controller(prefix="preflight.feeders")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    create_service: Final[Callable[[], Service]]

    @property
    def service(self) -> Service:
        return self.create_service()

    @rpc.notifier
    async def changed(self):
        yield await self.get()

        def transformer(event: SavedEvent[m.Check]) -> Check:
            return Check.from_model(event.check)

        with stream(self.service.store.on_saved, transformer=transformer) as events:
            async for saved in events:
                yield saved

    @rpc.method
    async def get(self) -> Check | None:
        with suppress(NotFoundError):
            return Check.from_model(self.service.get())
        return None

    @rpc.method
    def start(self) -> Check:
        check = self.service.start()
        return Check.from_model(check)

    @rpc.method
    def start_checking(self) -> Check:
        check = self.service.start_checking()
        return Check.from_model(check)

    @rpc.method
    def confirm(self) -> Check:
        check = self.service.confirm()
        return Check.from_model(check)

    @rpc.method
    def skip(self) -> Check:
        check = self.service.skip()
        return Check.from_model(check)


@rpc.controller(prefix="preflight.feeder")
@dataclass(kw_only=True, slots=True, frozen=True)
class FeederController:
    create_service: Final[Callable[[], Service]]

    @property
    def service(self) -> FeederService:
        return self.create_service().current_feeder

    @rpc.notifier
    async def changed(self):
        yield await self.get()

        def transformer(event: SavedEvent[m.Check]):
            if (feeder := event.check.current_feeder) is None:
                return None

            return FeederCheck.from_model(feeder)

        with stream(self.service.store.on_saved, transformer=transformer) as events:
            async for saved in events:
                if saved is None:
                    continue
                yield saved

    @rpc.method
    async def get(self) -> FeederCheck | None:
        with suppress(NotFoundError):
            if (feeder := self.service.get()) is None:
                return None
            return FeederCheck.from_model(feeder)

    @rpc.method
    def start(self) -> FeederCheck:
        feeder = self.service.start()
        return FeederCheck.from_model(feeder)

    @rpc.method
    def check_presence(self) -> FeederCheck:
        feeder = self.service.check_presence()
        return FeederCheck.from_model(feeder)

    @rpc.method
    def check_pick_position(self) -> FeederCheck:
        feeder = self.service.check_pick_position()
        return FeederCheck.from_model(feeder)

    @rpc.method
    def adjust_pick_position(self, position: Vec3) -> FeederCheck:
        feeder = self.service.adjust_pick_position(position)
        return FeederCheck.from_model(feeder)

    @rpc.method
    def confirm_pick_position(self) -> FeederCheck:
        feeder = self.service.confirm_pick_position()
        return FeederCheck.from_model(feeder)

    @rpc.method
    def skip(self) -> FeederCheck:
        feeder = self.service.skip()
        return FeederCheck.from_model(feeder)


class Check(Schema, frozen=True):
    state: m.State
    current_feeder: str | None
    feeders: Sequence[FeederCheck]
    is_optional: bool
    is_all_feeders_done: bool
    is_ready_for_flight: bool

    is_done: bool
    outcome: Outcome

    @classmethod
    def from_model(cls, check: m.Check):
        return cls(
            state=check.state,
            current_feeder=check.current_feeder.name if check.current_feeder else None,
            feeders=[FeederCheck.from_model(feeder_) for feeder_ in check.feeders],
            is_optional=check.is_optional,
            is_all_feeders_done=check.is_all_feeders_done,
            is_ready_for_flight=check.is_ready_for_flight,
            is_done=check.is_done,
            outcome=check.outcome,
        )


class FeederCheck(Schema, frozen=True):
    state: m.FeederState

    name: str
    part: str | None
    nozzle: str
    pick_position: Vec3 | None
    rotation: Angle
    feed_distance_mm: float
    rotation_in_tape: Angle
    photon_address: int | None

    is_present: bool
    is_confirmed: bool

    is_optional: bool
    is_done: bool

    outcome: Outcome

    @classmethod
    def from_model(cls, check: m.FeederCheck):
        return cls(
            state=check.state,
            name=check.feeder.name,
            nozzle=check.feeder.nozzle,
            part=check.feeder.part,
            pick_position=check.feeder.pick_position,
            rotation=check.feeder.rotation,
            rotation_in_tape=check.feeder.rotation_in_tape,
            feed_distance_mm=check.feeder.feed_distance_mm,
            photon_address=check.feeder.photon_address,
            is_present=check.is_present,
            is_confirmed=check.is_confirmed,
            is_optional=check.is_optional,
            is_done=check.is_done,
            outcome=check.outcome,
        )


FeederCheck.model_rebuild()
Check.model_rebuild()
