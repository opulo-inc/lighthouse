# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec2, Vec3
from glimmer.common.schema import Schema
from glimmer.dogfood.app.checks import measurement
from glimmer.dogfood.common import rpc

from . import model as m
from .service import Service


@rpc.controller(prefix="flows.secondary_nozzle")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    rpcsvc: Final[rpc.IService]
    svc: Final[Service]

    def __post_init__(self):
        def notify_changed(check: m.Flow):
            self.rpcsvc.notify(
                "flows.secondary_nozzle",
                Flow.from_model(check),
            )

        self.svc.on_changed(notify_changed)

    @rpc.method
    async def get(self) -> Flow | None:
        return Flow.from_model(self.svc.get())

    @rpc.method
    def start(self) -> Flow:
        check = self.svc.start()
        return Flow.from_model(check)

    @rpc.method
    def move_to_reference(self) -> Flow:
        check = self.svc.move_to_reference()
        return Flow.from_model(check)

    @rpc.method
    def measure(self) -> Flow:
        check = self.svc.measure()
        return Flow.from_model(check)

    @rpc.method
    def adjust_position(self, *, position: Vec2 | Vec3) -> Flow:
        check = self.svc.adjust_position(position)
        return Flow.from_model(check)

    @rpc.method
    def adjust_options(self, *, options: measurement.NozzleOptions) -> Flow:
        check = self.svc.adjust_options(options)
        return Flow.from_model(check)

    @rpc.method
    def confirm_measured(self) -> Flow:
        check = self.svc.confirm_measured()
        return Flow.from_model(check)

    @rpc.method
    def confirm_manual(self) -> Flow:
        check = self.svc.confirm_manual()
        return Flow.from_model(check)

    @rpc.method
    def skip(self) -> Flow:
        check = self.svc.skip()
        return Flow.from_model(check)


class Flow(Schema, frozen=True):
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
    outcome: m.StepOutcome

    @classmethod
    def from_model(cls, check: m.Flow):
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
            outcome=check.outcome,
        )


Flow.model_rebuild()
