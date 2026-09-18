# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator, Sequence
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Angle, Vec3
from glimmer.common.schema import Schema
from glimmer.dogfood.app.preflight.check import Outcome
from glimmer.dogfood.app.service_context import IServiceContext
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.store import DoesNotExistError

from . import model as m
from .service import FeederService, IReadOnlyFeederService, IReadOnlyService, Service


def create_controllers(
    *,
    ctx: IServiceContext[Service],
    ro_ctx: IServiceContext[IReadOnlyService],
):
    yield Controller(ctx=ctx, ro_ctx=ro_ctx)
    yield FeederController(ctx=ctx, ro_ctx=ro_ctx)


@rpc.controller(prefix="preflight.feeders")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    ctx: Final[IServiceContext[Service]]
    ro_ctx: Final[IServiceContext[IReadOnlyService]]

    @rpc.notifier
    def changed(self, notify):
        with self.ro_ctx() as svc:
            with suppress(DoesNotExistError):
                notify(Check.from_model(svc.get()))

            def handle_changed(check: m.Check):
                notify(Check.from_model(check))

            return svc.on_changed(handle_changed)

    @rpc.method
    async def get(self) -> Check | None:
        with self.ro_ctx() as svc, suppress(DoesNotExistError):
            return Check.from_model(svc.get())
        return None

    @rpc.method
    def start(self) -> Check:
        with self.ctx() as svc:
            check = svc.start()
        return Check.from_model(check)

    @rpc.method
    def start_checking(self) -> Check:
        with self.ctx() as svc:
            check = svc.start_checking()
        return Check.from_model(check)

    @rpc.method
    def confirm(self) -> Check:
        with self.ctx() as svc:
            check = svc.confirm()
        return Check.from_model(check)

    @rpc.method
    def skip(self) -> Check:
        with self.ctx() as svc:
            check = svc.skip()
        return Check.from_model(check)


@rpc.controller(prefix="preflight.feeder")
@dataclass(kw_only=True, slots=True, frozen=True)
class FeederController:
    ctx: Final[IServiceContext[Service]]
    ro_ctx: Final[IServiceContext[IReadOnlyService]]

    @rpc.notifier
    def changed(self, notify):
        with self.ro_ctx() as svc:

            def to_schema(check: m.Check):
                if (feeder := check.current_feeder) is None:
                    return None
                return FeederCheck.from_model(feeder)

            with suppress(DoesNotExistError):
                notify(to_schema(svc.get()))

            def handle_changed(check: m.Check):
                notify(to_schema(check))

            return svc.on_changed(handle_changed)

    @contextmanager
    def _feeder_ro_svc(self) -> Generator[IReadOnlyFeederService]:
        with self.ro_ctx() as svc:
            yield svc.current_feeder

    @contextmanager
    def _feeder_svc(self) -> Generator[FeederService]:
        with self.ctx() as svc:
            yield svc.current_feeder

    @rpc.method
    async def get(self) -> FeederCheck | None:
        with self._feeder_ro_svc() as svc, suppress(DoesNotExistError):
            if (feeder := svc.get()) is None:
                return None
            return FeederCheck.from_model(feeder)

    @rpc.method
    def start(self) -> FeederCheck:
        with self._feeder_svc() as svc:
            feeder = svc.start()
        return FeederCheck.from_model(feeder)

    @rpc.method
    def check_presence(self) -> FeederCheck:
        with self._feeder_svc() as svc:
            feeder = svc.check_presence()
        return FeederCheck.from_model(feeder)

    @rpc.method
    def check_pick_position(self) -> FeederCheck:
        with self._feeder_svc() as svc:
            feeder = svc.check_pick_position()
        return FeederCheck.from_model(feeder)

    @rpc.method
    def adjust_pick_position(self, position: Vec3) -> FeederCheck:
        with self._feeder_svc() as svc:
            feeder = svc.adjust_pick_position(position)
        return FeederCheck.from_model(feeder)

    @rpc.method
    def confirm_pick_position(self) -> FeederCheck:
        with self._feeder_svc() as svc:
            feeder = svc.confirm_pick_position()
        return FeederCheck.from_model(feeder)

    @rpc.method
    def skip(self) -> FeederCheck:
        with self._feeder_svc() as svc:
            feeder = svc.skip()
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
