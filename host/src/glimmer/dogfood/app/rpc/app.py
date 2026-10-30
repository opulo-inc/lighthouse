# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.dogfood.app import App, AppState
from glimmer.dogfood.common import rpc


@rpc.controller(prefix="app")
@dataclass(kw_only=True, repr=False, slots=True)
class AppController:
    app: Final[App]

    @rpc.method
    async def get(self) -> AppState:
        return self.app.get_state()

    @rpc.notifier
    def changed(self, notify):
        notify(self.app.get_state())

        def handle_changed(state: AppState):
            notify(state)

        return self.app.on_state_changed(handle_changed)

    @rpc.method
    def reload_config(self) -> None:
        self.app.reload_config()

    @rpc.method
    def edit_settings(self) -> None:
        self.app.edit_settings()

    @rpc.method
    def start_setup_wizard(self) -> None:
        self.app.start_setup_wizard()

    @rpc.method
    def manage_jobs(self) -> None:
        self.app.manage_projects()

    @rpc.method
    def load_job(self, name: str) -> None:
        self.app.load_job(name)

    @rpc.method
    def start_preflight(self) -> None:
        self.app.start_preflight()

    @rpc.method
    def restart_flight(self) -> None:
        self.app.restart_flight()

    @rpc.method
    def internal_direct_start_flight(self) -> None:
        self.app.testing__directly_go_to_flight()

    @rpc.method
    def exit_flight(self) -> None:
        self.app.exit_flight()
