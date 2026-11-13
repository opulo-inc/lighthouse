# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.common.schema import Schema
from glimmer.dogfood.app.checks import StepOutcome
from glimmer.dogfood.common import rpc

from . import model as m
from .service import Service


@rpc.controller(prefix="preflight.feeders")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    rpcsvc: Final[rpc.IService]
    svc: Final[Service]

    def __post_init__(self):
        def notify_changed(check: m.Flow):
            self.rpcsvc.notify(
                "preflight.feeders",
                Flow.from_model(check),
            )

        self.svc.on_changed(notify_changed)

    @rpc.method
    async def get(self) -> Flow:
        return Flow.from_model(self.svc.get())

    @rpc.method
    def start(self) -> Flow:
        check = self.svc.start()
        return Flow.from_model(check)

    @rpc.method
    def start_checking_feeder(self, feeder_name: str) -> Flow:
        return Flow.from_model(self.svc.start_checking_feeder(feeder_name))

    @rpc.method
    def confirm(self) -> Flow:
        return Flow.from_model(self.svc.confirm())


class Flow(Schema, frozen=True):
    state: m.State
    current_feeder: str | None
    outcome: StepOutcome

    @classmethod
    def from_model(cls, check: m.Flow):
        return cls(
            state=check.state,
            outcome=check.outcome,
            current_feeder=check.current_feeder,
        )
