# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec2, Vec3
from glimmer.common.schema import Schema
from glimmer.dogfood.app.preflight import measurement
from glimmer.dogfood.app.preflight.check import Outcome
from glimmer.dogfood.common import rpc

from . import model as m
from .service import Repository, Service


def setup(
    *,
    rpc: rpc.Registrar,
    repository: Repository,
    create_service: Callable[[], Service],
):
    rpc.register(
        controller=Controller(
            create_service=create_service,
        ),
    )

    def handle_changed():
        if (check := repository.optional()) is None:
            return
        rpc.notify(
            "preflight.secondary_nozzle",
            [Check.from_model(check)],
        )

    repository.add_listener(handle_changed)


@rpc.controller(prefix="preflight.secondary_nozzle")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    create_service: Final[Callable[[], Service]]

    @property
    def service(self) -> Service:
        return self.create_service()

    @rpc.method
    async def get(self) -> Check | None:
        if (check := self.service.get()) is None:
            return None
        return Check.from_model(check)

    @rpc.method
    def start(self) -> Check:
        check = self.service.start()
        return Check.from_model(check)

    @rpc.method
    def move_to_reference(self) -> Check:
        check = self.service.move_to_reference()
        return Check.from_model(check)

    @rpc.method
    def measure(self) -> Check:
        check = self.service.measure()
        return Check.from_model(check)

    @rpc.method
    def adjust_position(self, *, position: Vec2 | Vec3) -> Check:
        check = self.service.adjust_position(position)
        return Check.from_model(check)

    @rpc.method
    def adjust_options(self, *, options: measurement.NozzleOptions) -> Check:
        check = self.service.adjust_options(options)
        return Check.from_model(check)

    @rpc.method
    def confirm_measured(self) -> Check:
        check = self.service.confirm_measured()
        return Check.from_model(check)

    @rpc.method
    def confirm_manual(self) -> Check:
        check = self.service.confirm_manual()
        return Check.from_model(check)

    @rpc.method
    def skip(self) -> Check:
        check = self.service.skip()
        return Check.from_model(check)


class Check(Schema, frozen=True):
    state: m.State
    name: str
    reference_position: Vec3
    initial_offset: Vec3
    position: Vec3
    initial_position: Vec3
    options: measurement.NozzleOptions
    result: measurement.rpc.XYResult | None
    offset: Vec3
    was_manual: bool
    is_done: bool
    outcome: Outcome

    @classmethod
    def from_model(cls, check: m.Check):
        return cls(
            state=check.state,
            name=check.name,
            reference_position=check.reference_position,
            initial_offset=check.initial_offset,
            initial_position=check.initial_position,
            position=check.position,
            offset=check.offset,
            options=check.options,
            was_manual=check.was_manual,
            result=measurement.rpc.to_schema(check.result),
            is_done=check.is_done,
            outcome=check.outcome,
        )


Check.model_rebuild()
