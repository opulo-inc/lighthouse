# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec3
from glimmer.common.schema import Schema
from glimmer.dogfood.app.checks import StepOutcome
from glimmer.dogfood.common import rpc

from . import model as m
from .service import FeederService, Service


def setup(
    rpcsvc: rpc.IService,
    svc: Service,
    prefix: str | None = None,
):
    rpcsvc.register(
        Controller(
            rpcsvc=rpcsvc,
            svc=svc,
            prefix=prefix,
        ),
        prefix=prefix,
    )
    rpcsvc.register(
        FeederController(
            rpcsvc=rpcsvc,
            svc=svc,
            prefix=prefix,
        ),
        prefix=prefix,
    )


@rpc.controller(prefix="feeders")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    prefix: Final[str | None] = None
    rpcsvc: Final[rpc.IService]
    svc: Final[Service]

    def __post_init__(self):
        def notify_changed(check: m.Check):
            self.rpcsvc.notify(
                rpc.join_prefix("feeders"),
                Check.from_model(check),
            )

        self.svc.on_changed(notify_changed)

    @rpc.method
    async def get(self) -> Check | None:
        return Check.from_model(self.svc.get())

    @rpc.method
    def start(self) -> Check:
        check = self.svc.start()
        return Check.from_model(check)

    @rpc.method
    def start_checking(self) -> Check:
        check = self.svc.start_checking()
        return Check.from_model(check)

    @rpc.method
    def confirm(self) -> Check:
        check = self.svc.confirm()
        return Check.from_model(check)

    @rpc.method
    def skip(self) -> Check:
        check = self.svc.skip()
        return Check.from_model(check)


@rpc.controller(prefix="feeder")
@dataclass(kw_only=True, slots=True, frozen=True)
class FeederController:
    prefix: Final[str | None] = None
    rpcsvc: Final[rpc.IService]
    svc: Final[Service]

    def __post_init__(self):
        def notify_changed(check: m.Check):
            current = check.current_feeder
            self.rpcsvc.notify(
                rpc.join_prefix(self.prefix, "feeder"),
                FeederCheck.from_model(current) if current is not None else None,
            )

        self.svc.on_changed(notify_changed)

    @property
    def feedersvc(self) -> FeederService:
        return self.svc.current_feeder

    @rpc.method
    async def get(self) -> FeederCheck | None:
        if (feeder := self.feedersvc.get()) is None:
            return None
        return FeederCheck.from_model(feeder)

    @rpc.method
    def start(self) -> FeederCheck:
        feeder = self.feedersvc.start()
        return FeederCheck.from_model(feeder)

    @rpc.method
    def check_presence(self) -> FeederCheck:
        feeder = self.feedersvc.check_presence()
        return FeederCheck.from_model(feeder)

    @rpc.method
    def check_pick_position(self) -> FeederCheck:
        feeder = self.feedersvc.check_pick_position()
        return FeederCheck.from_model(feeder)

    @rpc.method
    def adjust_pick_position(self, position: Vec3) -> FeederCheck:
        feeder = self.feedersvc.adjust_pick_position(position)
        return FeederCheck.from_model(feeder)

    @rpc.method
    def confirm_pick_position(self) -> FeederCheck:
        feeder = self.feedersvc.confirm_pick_position()
        return FeederCheck.from_model(feeder)

    @rpc.method
    def skip(self) -> FeederCheck:
        feeder = self.feedersvc.skip()
        return FeederCheck.from_model(feeder)


class Check(Schema, frozen=True):
    state: m.State
    current_feeder: str | None
    feeders: Sequence[FeederCheck]
    is_optional: bool
    is_all_feeders_done: bool
    is_ready_for_flight: bool

    is_done: bool
    outcome: StepOutcome

    @classmethod
    def from_model(cls, check: m.Check):
        return cls(
            state=check.state,
            current_feeder=check.current_feeder.name if check.current_feeder else None,
            feeders=[FeederCheck.from_model(feeder_) for feeder_ in check.feeders],
            is_optional=check.is_optional,
            is_all_feeders_done=check.is_all_feeders_done,
            is_ready_for_flight=check.is_all_feeders_ready,
            is_done=check.is_done,
            outcome=check.outcome,
        )


class FeederCheck(Schema, frozen=True):
    state: m.FeederState

    name: str

    is_present: bool
    is_confirmed: bool
    is_optional: bool
    is_done: bool

    outcome: StepOutcome

    @classmethod
    def from_model(cls, check: m.FeederCheck):
        return cls(
            state=check.state,
            name=check.feeder.name,
            is_present=check.is_present,
            is_confirmed=check.is_confirmed,
            is_optional=check.is_optional,
            is_done=check.is_done,
            outcome=check.outcome,
        )


FeederCheck.model_rebuild()
Check.model_rebuild()
