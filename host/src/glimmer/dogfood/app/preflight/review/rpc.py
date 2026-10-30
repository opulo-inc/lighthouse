# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from contextlib import suppress
from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry.vec3 import Vec3
from glimmer.common.schema import Schema
from glimmer.dogfood.app.service_context import IServiceContext
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.store import DoesNotExistError

from . import model as m
from .service import IReadOnlyService, Service


@rpc.controller(prefix="review")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    ctx: Final[IServiceContext[Service]]
    ro_ctx: Final[IServiceContext[IReadOnlyService]]

    @rpc.notifier
    def changed(self, notify):
        with self.ro_ctx() as svc:
            with suppress(DoesNotExistError):
                notify(Check.from_model(svc.get()))

            def handle_changed(check):
                notify(Check.from_model(check))

            return svc.on_changed(handle_changed)

    @rpc.method
    async def get(self) -> Check | None:
        with self.ro_ctx() as svc, suppress(DoesNotExistError):
            return Check.from_model(svc.get())
        return None

    @rpc.method
    def start(self) -> Check:
        with self.ctx() as svc:
            check = svc.start()
        return Check.from_model(check)

    @rpc.method
    def move_to_park(self) -> Check:
        with self.ctx() as svc:
            check = svc.move_to_park()
        return Check.from_model(check)

    @rpc.method
    def view_item(self, item: m.ViewableItem, view: m.View) -> Check:
        with self.ctx() as svc:
            check = svc.view_item(item, view)
        return Check.from_model(check)

    @rpc.method
    def confirm(self) -> Check:
        with self.ctx() as svc:
            check = svc.confirm()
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
