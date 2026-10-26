# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.common.schema import Schema
from glimmer.dogfood.common import rpc

from . import model as m
from .service import Service


@rpc.controller(prefix="settings")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    rpcsvc: Final[rpc.IService]
    svc: Final[Service]

    def __post_init__(self):
        def notify_changed(state: m.SettingsState):
            self.rpcsvc.notify("settings", SettingsState.from_model(state))

        notify_changed(self.svc.get())
        self.svc.on_changed(notify_changed)

    @rpc.method
    async def get(self) -> SettingsState:
        return SettingsState.from_model(self.svc.get())

    @rpc.method
    def save(self, settings: m.SimplifiedSettings) -> SettingsState:
        state = self.svc.save(settings)
        return SettingsState.from_model(state)

    @rpc.method
    def save_and_apply(self, settings: m.SimplifiedSettings) -> SettingsState:
        self.svc.save_and_apply(settings)
        return SettingsState.from_model(self.svc.get())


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
