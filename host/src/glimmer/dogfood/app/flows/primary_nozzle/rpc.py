# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec3
from glimmer.common.schema import Schema
from glimmer.dogfood.common import rpc

from . import model as m
from .service import Service


@rpc.controller(prefix="flows.primary_nozzle")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    rpcsvc: Final[rpc.IService]
    svc: Final[Service]

    def __post_init__(self):
        def notify_changed(check: m.Flow):
            self.rpcsvc.notify(
                "flows.primary_nozzle",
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
    def adjust_position(self, *, position: Vec3) -> Flow:
        check = self.svc.adjust_position(position)
        return Flow.from_model(check)

    @rpc.method
    def confirm(self) -> Flow:
        check = self.svc.confirm()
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
    offset: Vec3
    outcome: m.StepOutcome

    @classmethod
    def from_model(cls, flow: m.Flow):
        return cls(
            state=flow.state,
            name=flow.name,
            reference_position=flow.reference_position,
            initial_offset=flow.initial_offset,
            initial_position=flow.initial_position,
            position=flow.position,
            offset=flow.offset,
            outcome=flow.outcome,
        )


Flow.model_rebuild()
