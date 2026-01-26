# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.common import system_info
from glimmer.dogfood.common import rpc

from . import flight, job, preflight
from .app import App
from .repository import AppState


def setup(app: App, rpc: rpc.Service):
    log = rpc.log

    rpc.register(
        HostController(),
    )
    rpc.register(
        AppController(app=app),
    )
    job.rpc.setup(
        rpc=rpc,
        repository=app.datastore.job,
        create_service=lambda: app.job,
    )
    preflight.rpc.setup(
        rpc=rpc,
        repository=app.datastore.preflight,
        create_service=lambda: app.preflight,
    )
    flight.rpc.setup(
        rpc=rpc,
        repository=app.datastore.flight,
        runner=app.flight_runner,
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
        return self.app.datastore.app.get()

    @rpc.method
    def start_preflight(self) -> None:
        self.app.start_preflight()

    @rpc.method
    def start_flight(self) -> None:
        self.app.start_flight()


@rpc.controller(prefix="host")
@dataclass(kw_only=True, repr=False, slots=True)
class HostController:
    @rpc.method
    def system_info(self) -> system_info.SystemInfo:
        return system_info.system_info()
