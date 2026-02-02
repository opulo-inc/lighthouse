# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.dogfood.common import rpc

from . import flight, job, preflight
from .app import App
from .model import AppState


def setup(app: App, rpc: rpc.Service):
    log = rpc.log

    rpc.register(
        AppController(app=app),
    )

    def handle_app_saved(app_state: AppState):
        rpc.notify(
            "app",
            [app_state],
        )

    app.datastore.on_app_saved.add_listener(handle_app_saved)

    job.rpc.setup(
        rpc=rpc,
        create_service=lambda: app.job,
        on_job_saved=app.datastore.on_job_saved.add_listener,
    )

    preflight.rpc.setup(
        rpc=rpc,
        create_service=lambda: app.preflight,
        on_preflight_saved=app.datastore.on_preflight_saved.add_listener,
    )

    flight.rpc.setup(
        rpc=rpc,
        runner=app.flight_runner,
        on_flight_saved=app.datastore.on_flight_saved.add_listener,
    )

    log.debug("rpc setup, available methods: ")
    routes = rpc.routes
    for k in sorted(routes.keys()):
        log.debug(f" - {k}")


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
