# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from contextlib import suppress
from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec2
from glimmer.common.schema import Schema
from glimmer.dogfood.app.preflight import measurement
from glimmer.dogfood.app.preflight.check import Outcome
from glimmer.dogfood.app.service_context import IServiceContext
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.store import DoesNotExistError

from . import model as m
from .service import IReadOnlyService, Service


@rpc.controller(prefix="preflight.fiducial")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    ctx: Final[IServiceContext[Service]]
    ro_ctx: Final[IServiceContext[IReadOnlyService]]

    @rpc.notifier
    def changed(self, notify):
        with self.ro_ctx() as svc:
            with suppress(DoesNotExistError):
                notify(Check.from_model(svc.get()))

            def handle_changed(check: m.Check):
                with suppress(DoesNotExistError):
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
    def move_to_initial(self) -> Check:
        with self.ctx() as svc:
            check = svc.move_to_initial()
        return Check.from_model(check)

    @rpc.method
    def measure(self) -> Check:
        with self.ctx() as svc:
            check = svc.measure()
        return Check.from_model(check)

    @rpc.method
    def adjust_position(self, *, position: Vec2) -> Check:
        with self.ctx() as svc:
            check = svc.adjust_position(position)
        return Check.from_model(check)

    @rpc.method
    def adjust_options(self, *, options: measurement.FiducialOptions) -> Check:
        with self.ctx() as svc:
            check = svc.adjust_options(options)
        return Check.from_model(check)

    @rpc.method
    def confirm_measured(self) -> Check:
        with self.ctx() as svc:
            check = svc.confirm_measured()
        return Check.from_model(check)

    @rpc.method
    def confirm_manual(self) -> Check:
        with self.ctx() as svc:
            check = svc.confirm_manual()
        return Check.from_model(check)

    @rpc.method
    def skip(self) -> Check:
        with self.ctx() as svc:
            check = svc.skip()
        return Check.from_model(check)


class Check(Schema, frozen=True):
    name: str
    board_name: str
    board_position: Vec2

    state: m.State
    initial_position: Vec2 | None
    position: Vec2 | None
    options: measurement.FiducialOptions
    result: measurement.rpc.XYResult | None
    is_optional: bool
    was_manual: bool

    is_done: bool
    outcome: Outcome

    @classmethod
    def from_model(cls, check: m.Check):
        return cls(
            name=check.fiducial.name,
            board_name=check.fiducial.board.name,
            board_position=check.fiducial.position,
            state=check.state,
            initial_position=check.initial_position,
            position=check.position,
            options=check.options,
            result=measurement.rpc.to_schema(check.result),
            is_optional=check.is_optional,
            was_manual=check.was_manual,
            is_done=check.is_done,
            outcome=check.outcome,
        )


Check.model_rebuild()
