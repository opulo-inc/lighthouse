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


@rpc.controller(prefix="review")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    prefix: Final[str | None] = None
    rpcsvc: Final[rpc.IService]
    svc: Final[Service]

    def __post_init__(self):
        def notify_changed(check: m.Check):
            self.rpcsvc.notify(
                rpc.join_prefix("review"),
                Check.from_model(check),
            )

        self.svc.on_changed(notify_changed)

    @rpc.method
    async def get(self) -> Check:
        return Check.from_model(self.svc.get())

    @rpc.method
    def start(self) -> Check:
        check = self.svc.start()
        return Check.from_model(check)

    @rpc.method
    def move_to_park(self) -> Check:
        check = self.svc.move_to_park()
        return Check.from_model(check)

    @rpc.method
    def view_item(self, item: m.ViewableItem, view: m.View) -> Check:
        check = self.svc.view_item(item, view)
        return Check.from_model(check)

    @rpc.method
    def confirm(self) -> Check:
        check = self.svc.confirm()
        return Check.from_model(check)


class Check(Schema, frozen=True):
    state: m.State
    view: m.View | None
    item: m.ViewableItem | None
    position: Vec3 | None
    is_done: bool
    outcome: m.StepOutcome

    @classmethod
    def from_model(cls, review: m.Check):
        return cls(
            state=review.state,
            item=review.item,
            view=review.view,
            position=review.position,
            is_done=review.is_done,
            outcome=review.outcome,
        )
