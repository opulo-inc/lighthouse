# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Angle, Vec3
from glimmer.common.schema import Schema
from glimmer.dogfood2.app.preflight.check import Outcome
from glimmer.dogfood2.common.rpc import Service as RPCService
from glimmer.dogfood2.common.rpc import controller, method

from . import model as m
from .service import FeederService, Repository, Service


def setup(
    *,
    rpc: RPCService,
    repository: Repository,
    create_service: Callable[[], Service],
):
    rpc.register_controller(
        controller=Controller(
            create_service=create_service,
        ),
    )
    rpc.register_controller(
        controller=FeederController(
            create_service=create_service,
        ),
    )

    def handle_changed():
        check = repository.get()

        rpc.notify(
            "preflight.feeders",
            dict(
                feeders=Check.from_model(check),
            ),
        )

        if check.current_feeder:
            rpc.notify(
                "preflight.feeder",
                dict(
                    feeder=FeederCheck.from_model(check.current_feeder),
                ),
            )

    repository.add_listener(handle_changed)


@controller(prefix="preflight.feeders")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    create_service: Final[Callable[[], Service]]

    @property
    def service(self) -> Service:
        return self.create_service()

    @method
    def get(self) -> Check:
        check = self.service.check.get()
        return Check.from_model(check)

    @method
    def start(self) -> None:
        self.service.start()

    @method
    def start_checking(self) -> None:
        self.service.start_checking()

    @method
    def confirm(self) -> None:
        self.service.confirm()

    @method
    def skip(self) -> None:
        self.service.skip()


@controller(prefix="preflight.feeder")
@dataclass(kw_only=True, slots=True, frozen=True)
class FeederController:
    create_service: Final[Callable[[], Service]]

    @property
    def service(self) -> FeederService:
        feeder = self.create_service().current_feeder
        if not feeder:
            msg = "No current feeder"
            # TODO: Use an RPC error type
            raise RuntimeError(msg)
        return feeder

    @method
    def get(self) -> FeederCheck:
        feeder = self.service.feeder
        return FeederCheck.from_model(feeder)

    @method
    def start(self):
        self.service.start()

    @method
    def check_presence(self):
        self.service.check_presence()

    @method
    def check_pick_position(self):
        self.service.check_pick_position()

    @method
    def adjust_pick_position(self, position: Vec3):
        self.service.adjust_pick_position(position)

    @method
    def confirm_pick_position(self) -> None:
        self.service.confirm_pick_position()

    @method
    def skip(self):
        self.service.skip()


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
