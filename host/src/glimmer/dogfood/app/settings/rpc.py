# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.common.result import unwrap
from glimmer.common.schema import Schema
from glimmer.dogfood.app.service_context import IServiceContext
from glimmer.dogfood.common import rpc

from .model import ApplyActions, SimplifiedSettings
from .service import IReadOnlyService, Service


@rpc.controller(prefix="settings")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    ctx: Final[IServiceContext[Service]]
    ro_ctx: Final[IServiceContext[IReadOnlyService]]

    @rpc.notifier
    def changed(self, notify):
        with self.ro_ctx() as svc:
            on_changed = svc.on_changed
            notify(svc.get())

        def handle_changed(settings: SimplifiedSettings):
            notify(settings)

        return on_changed(handle_changed)

    @rpc.method
    async def get(self) -> SimplifiedSettings:
        with self.ro_ctx() as svc:
            return svc.get()

    @rpc.method
    async def save(self, settings: SimplifiedSettings) -> SaveResponse:
        with self.ctx() as svc:
            settings, apply_actions = svc.save(settings)
            return SaveResponse(settings=settings, apply_actions=apply_actions)

    @rpc.method
    async def save_and_apply(self, settings: SimplifiedSettings) -> SimplifiedSettings:
        with self.ctx() as svc:
            return unwrap(svc.save_and_apply(settings))


class SaveResponse(Schema, frozen=True):
    settings: SimplifiedSettings
    apply_actions: ApplyActions
