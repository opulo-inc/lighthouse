# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec2
from glimmer.common.schema import Schema
from glimmer.dogfood.app.checks import measurement
from glimmer.dogfood.common import rpc

from . import model as m
from .service import Service


@rpc.controller(prefix="flows.visual_home")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    rpcsvc: Final[rpc.IService]
    svc: Final[Service]

    def __post_init__(self):
        def notify_changed(check: m.Flow):
            self.rpcsvc.notify(
                "flows.visual_home",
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
    def move_to_initial(self) -> Flow:
        check = self.svc.move_to_initial()
        return Flow.from_model(check)

    @rpc.method
    def measure(self) -> Flow:
        check = self.svc.measure()
        return Flow.from_model(check)

    @rpc.method
    def adjust_position(self, *, position: Vec2) -> Flow:
        check = self.svc.adjust_position(position)
        return Flow.from_model(check)

    @rpc.method
    def adjust_options(self, *, options: measurement.FiducialOptions) -> Flow:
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
    initial_position: Vec2 | None
    measured_position: Vec2 | None
    position: Vec2 | None
    options: measurement.FiducialOptions
    result: measurement.rpc.XYResult | None
    is_optional: bool
    was_manual: bool
    outcome: m.StepOutcome

    @classmethod
    def from_model(cls, flow: m.Flow):
        return cls(
            state=flow.state,
            initial_position=flow.initial_position,
            measured_position=flow.measured_position,
            position=flow.position,
            options=flow.options,
            result=measurement.rpc.to_schema(flow.home_result),
            is_optional=flow.is_optional,
            was_manual=flow.was_manual,
            outcome=flow.outcome,
        )


Flow.model_rebuild()
