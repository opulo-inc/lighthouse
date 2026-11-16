# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec3
from glimmer.common.geometry.vec2 import Vec2
from glimmer.common.schema import Schema
from glimmer.dogfood.common import rpc

from . import model as m
from .service import Service


class Flow(Schema, frozen=True, from_attributes=True):
    feeder_name: str
    state: m.State
    outcome: m.StepOutcome


@rpc.controller(prefix="flows.setup_strip_feeder")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    rpcsvc: Final[rpc.IService]
    svc: Final[Service]

    def __post_init__(self):
        def notify_changed(flow: m.Flow | None):
            self.rpcsvc.notify(
                "flows.setup_strip_feeder",
                Flow.model_validate(flow) if flow else None,
            )

        self.svc.on_changed(notify_changed)

    @rpc.method
    async def get(self) -> Flow | None:
        return Flow.model_validate(self.svc.get())

    @rpc.method
    def start(self) -> Flow:
        return Flow.model_validate(self.svc.start())

    @rpc.method
    def move_to_initial(self) -> Flow:
        return Flow.model_validate(self.svc.move_to_initial())

    @rpc.method
    def move_xy(self, position: Vec2) -> Flow:
        return Flow.model_validate(self.svc.move_xy(position))

    @rpc.method
    def confirm_xy(self) -> Flow:
        return Flow.model_validate(self.svc.confirm_xy())

    @rpc.method
    def move_xyz(self, position: Vec3) -> Flow:
        return Flow.model_validate(self.svc.move_xyz(position))

    @rpc.method
    def confirm_xyz(self) -> Flow:
        return Flow.model_validate(self.svc.confirm_xyz())

    @rpc.method
    def confirm_config(self) -> Flow:
        return Flow.model_validate(self.svc.confirm_config())

    @rpc.method
    def confirm(self) -> Flow:
        return Flow.model_validate(self.svc.confirm())
