# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from contextlib import suppress
from dataclasses import dataclass
from typing import Final

from loglady import CapturedException

from glimmer.common.result import Result, map_either
from glimmer.common.schema import Schema
from glimmer.dogfood.app.checks import Outcome
from glimmer.dogfood.app.service_context import IServiceContext
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.store import DoesNotExistError

from . import model as m
from .service import IReadOnlyService, Service


@rpc.controller(prefix="camera_connection")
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
    def connect(self, top_device: str | None, bottom_device: str | None) -> Check:
        with self.ctx() as svc:
            check = svc.connect(top_device, bottom_device)
        return Check.from_model(check)

    @rpc.method
    def confirm(self) -> Check:
        with self.ctx() as svc:
            check = svc.confirm()
        return Check.from_model(check)


class Check(Schema, frozen=True):
    state: m.State
    top_device: str | None = None
    bottom_device: str | None = None
    top_status: Result[str | None, CapturedException] | None
    bottom_status: Result[str | None, CapturedException] | None
    is_done: bool
    outcome: Outcome

    @classmethod
    def from_model(cls, check: m.Check):
        return cls(
            state=check.state,
            top_device=check.top_device,
            bottom_device=check.bottom_device,
            top_status=map_either(
                check.top_status,
                lambda value: value,
                lambda error: CapturedException.create(error, stack_limit=5),
            ),
            bottom_status=map_either(
                check.bottom_status,
                lambda value: value,
                lambda error: CapturedException.create(error, stack_limit=5),
            ),
            is_done=check.is_done,
            outcome=check.outcome,
        )
