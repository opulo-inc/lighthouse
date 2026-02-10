# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.dogfood.app import App, AppState
from glimmer.dogfood.common import rpc


def setup(app: App, rpc: rpc.Service):
    rpc.register(
        AppController(app=app),
    )

    def handle_app_saved(app_state: AppState):
        rpc.notify(
            "app",
            [app_state],
        )

    app.datastore.on_app_saved.add_listener(handle_app_saved)


@rpc.controller(prefix="app")
@dataclass(kw_only=True, repr=False, slots=True)
class AppController:
    app: Final[App]

    @rpc.method
    async def get(self) -> AppState:
        return self.app.datastore.app()

    @rpc.method
    def start_preflight(self) -> None:
        self.app.start_preflight()

    @rpc.method
    def start_flight(self) -> None:
        self.app.start_flight()

    @rpc.method
    def internal_direct_start_flight(self) -> None:
        self.app.internal_direct_start_flight()
