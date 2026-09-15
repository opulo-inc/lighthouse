# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.dogfood.app import App, AppState
from glimmer.dogfood.app.app import StateSavedEvent
from glimmer.dogfood.common import rpc


@rpc.controller(prefix="app")
@dataclass(kw_only=True, repr=False, slots=True)
class AppController:
    app: Final[App]

    @rpc.method
    async def get(self) -> AppState:
        with self.app.datastore.ro() as ds:
            return ds.app_state.get()

    @rpc.notifier
    def changed(self, notify):
        with self.app.datastore.ro() as ds:
            notify(ds.app_state.get())

        def handle_saved(event: StateSavedEvent):
            notify(event.state)

        return self.app.on_state_saved(handle_saved)

    @rpc.method
    def reload_config(self) -> None:
        self.app.reload_config()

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
