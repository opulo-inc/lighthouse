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
from glimmer.dogfood.common.datastore import SavedEvent


@rpc.controller(prefix="app")
@dataclass(kw_only=True, repr=False, slots=True)
class AppController:
    app: Final[App]

    @rpc.method
    async def get(self) -> AppState:
        with self.app.datastore.reader() as s:
            return s.get(AppState)

    @rpc.notifier
    async def changed(self) -> AsyncGenerator[AppState]:
        yield await self.get()

        def transformer(event: SavedEvent) -> AppState | None:
            if isinstance(event.value, AppState):
                return event.value
            return None

        with stream(self.app.datastore.on_saved, transformer=transformer) as events:
            async for value in events:
                if value is not None:
                    yield value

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
