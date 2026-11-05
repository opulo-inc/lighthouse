# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from loglady import CapturedException

from glimmer.common.result import Result, map_either
from glimmer.common.schema import Schema
from glimmer.dogfood.common import rpc

from . import model as m
from .service import Service


@rpc.controller(prefix="flows.mechanical_home")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    rpcsvc: Final[rpc.IService]
    svc: Final[Service]

    def __post_init__(self):
        def notify_changed(check: m.Flow):
            self.rpcsvc.notify(
                "flows.mechanical_home",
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
    def prepare(self) -> Flow:
        check = self.svc.prepare()
        return Flow.from_model(check)

    @rpc.method
    def home(self) -> Flow:
        check = self.svc.home()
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
    is_optional: bool
    state: m.State
    home_result: Result[None, CapturedException] | None
    outcome: m.StepOutcome

    @classmethod
    def from_model(cls, flow: m.Flow):
        return cls(
            is_optional=flow.is_optional,
            state=flow.state,
            home_result=map_either(
                flow.home_result,
                lambda value: value,
                lambda error: CapturedException.create(
                    error,
                    stack_limit=5,
                ),
            ),
            outcome=flow.outcome,
        )
