# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.common.schema import Schema
from glimmer.dogfood.app.service_context import IServiceContext
from glimmer.dogfood.common import rpc

from . import model as m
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
            notify(SettingsState.from_model(svc.get()))

        def handle_changed(state: m.SettingsState):
            notify(SettingsState.from_model(state))

        return on_changed(handle_changed)

    @rpc.method
    async def get(self) -> SettingsState:
        with self.ro_ctx() as svc:
            return SettingsState.from_model(svc.get())

    @rpc.method
    async def save(self, settings: m.SimplifiedSettings) -> SettingsState:
        with self.ctx() as svc:
            state = svc.save(settings)
            return SettingsState.from_model(state)

    @rpc.method
    async def save_and_apply(self, settings: m.SimplifiedSettings) -> SettingsState:
        with self.ctx() as svc:
            svc.save_and_apply(settings)
            return SettingsState.from_model(svc.get())


class SettingsState(Schema, frozen=True):
    settings: m.SimplifiedSettings
    pending_apply_actions: m.ApplyActions | None = None
    apply_result: m.ApplyResult | None = None

    @classmethod
    def from_model(cls, state: m.SettingsState) -> SettingsState:
        return cls(
            settings=state.simplified,
            pending_apply_actions=state.pending_apply_actions,
            apply_result=state.apply_result,
        )
