# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.common import system_info
from glimmer.common.jsonrpc.messages import Notification
from glimmer.dogfood2.common.rpc import RPCServerService, controller, method

from . import preflight
from .app import App
from .job import rpc as job_schema
from .setup_job.rpc import SetupJobRPC


def setup(app: App, rpc: RPCServerService):
    log = rpc.log
    router = rpc.jsonrpc.router

    register_controllers(app, rpc)
    _setup_channels(app, rpc)

    log.debug("rpc setup, available methods: ")
    for k, _ in sorted(router.method_schemas.items()):
        log.debug(f" - {k}")


def register_controllers(app: App, rpc: RPCServerService):
    rpc.register_controller(
        HostRPC(),
    )

    rpc.register_controller(
        AppRPC(
            app=app,
        ),
    )

    rpc.register_controller(
        SetupJobRPC(
            repository=app.datastore.job,
        ),
    )

    preflight.rpc.register_controllers(rpc, app.preflight)


def _setup_channels(app: App, rpc: RPCServerService):
    # TODO: This is a bit messy

    def handle_job_changed():
        rpc.notify(
            Notification(
                method="datastore.job",
                params=dict(
                    job=job_schema.Job.from_model(app.datastore.job.get()),
                ),
            )
        )

    app.datastore.job.add_listener(handle_job_changed)

    def handle_preflight_changed():
        rpc.notify(
            Notification(
                method="datastore.preflight",
                params=dict(
                    preflight=preflight.rpc.Preflight.from_model(app.datastore.preflight.get()),
                ),
            )
        )

    app.datastore.preflight.add_listener(handle_preflight_changed)


@controller(prefix="app")
@dataclass(kw_only=True, repr=False, slots=True)
class AppRPC:
    app: Final[App]

    @method
    def start_preflight(self) -> None:
        self.app.start_preflight()


@controller(prefix="host")
@dataclass(kw_only=True, repr=False, slots=True)
class HostRPC:
    @method
    def system_info(self) -> system_info.SystemInfo:
        return system_info.system_info()
