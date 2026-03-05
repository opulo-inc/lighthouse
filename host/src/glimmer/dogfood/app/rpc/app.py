# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator
from dataclasses import dataclass
from typing import Final

from glimmer.common.event_stream import stream
from glimmer.dogfood.app import App, AppState
from glimmer.dogfood.common import rpc


@rpc.controller(prefix="app")
@dataclass(kw_only=True, repr=False, slots=True)
class AppController:
    app: Final[App]

    @rpc.method
    async def get(self) -> AppState:
        return self.app.datastore.app()

    @rpc.notifier
    async def changed(self) -> AsyncGenerator[AppState]:
        yield await self.get()

        with stream(self.app.datastore.on_app_saved) as events:
            async for _ in events:
                yield await self.get()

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
