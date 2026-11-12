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


class Flow(Schema, frozen=True, from_attributes=True):
    feeder_name: str
    state: m.State
    outcome: m.Outcome


@rpc.controller(prefix="flows.setup_photon_feeder")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    rpcsvc: Final[rpc.IService]
    svc: Final[Service]

    def __post_init__(self):
        def notify_changed(flow: m.Flow | None):
            self.rpcsvc.notify(
                "flows.setup_photon_feeder",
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
    def update_address(self, address: int) -> Flow:
        return Flow.model_validate(self.svc.update_address(address))

    @rpc.method
    def confirm_address(self) -> Flow:
        return Flow.model_validate(self.svc.confirm_address())

    @rpc.method
    def move(self, position: Vec3) -> Flow:
        return Flow.model_validate(self.svc.move(position))

    @rpc.method
    def confirm_config(self) -> Flow:
        return Flow.model_validate(self.svc.confirm_config())

    @rpc.method
    def confirm(self) -> Flow:
        return Flow.model_validate(self.svc.confirm())

    @rpc.method
    def cancel(self) -> Flow:
        return Flow.model_validate(self.svc.cancel())
