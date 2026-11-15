# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry.vec3 import Vec3
from glimmer.common.schema import Schema
from glimmer.dogfood.common import rpc

from . import model as m
from .service import Service


@rpc.controller(prefix="preflight.review")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    rpcsvc: Final[rpc.IService]
    svc: Final[Service]

    def __post_init__(self):
        def notify_changed(flow: m.Flow):
            self.rpcsvc.notify(
                "preflight.review",
                Flow.from_model(flow),
            )

        self.svc.on_changed(notify_changed)

    @rpc.method
    async def get(self) -> Flow:
        return Flow.from_model(self.svc.get())

    @rpc.method
    def start(self) -> Flow:
        flow = self.svc.start()
        return Flow.from_model(flow)

    @rpc.method
    def stop_viewing(self) -> Flow:
        flow = self.svc.stop_viewing()
        return Flow.from_model(flow)

    @rpc.method
    def view_item(self, item: m.ViewableItem, view: m.View) -> Flow:
        flow = self.svc.view_item(item, view)
        return Flow.from_model(flow)

    @rpc.method
    def confirm(self) -> Flow:
        flow = self.svc.confirm()
        return Flow.from_model(flow)


class Flow(Schema, frozen=True):
    state: m.State
    outcome: m.StepOutcome
    view: m.View | None
    item: m.ViewableItem | None
    position: Vec3 | None

    @classmethod
    def from_model(cls, review: m.Flow):
        return cls(
            state=review.state,
            outcome=review.outcome,
            item=review.item,
            view=review.view,
            position=review.position,
        )
