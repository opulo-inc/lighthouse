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
from .preflight import mechanical_home, visual_home
from .preflight.rpc import PreflightRPC
from .setup_job.rpc import SetupJobRPC


def setup_rpc(app: App, rpc: RPCServerService):
    log = rpc.log
    router = rpc.jsonrpc.router

    _setup_controllers(app, rpc)
    _setup_channels(app, rpc)

    log.debug("rpc setup, available methods: ")
    for k, _ in sorted(router.method_schemas.items()):
        log.debug(f" - {k}")


@controller(prefix="app")
@dataclass(kw_only=True, repr=False, slots=True)
class AppRPC:
    app: Final[App]

    @method
    def start_preflight(self) -> None:
        self.app.start_preflight()


def _setup_controllers(app: App, rpc: RPCServerService):
    router = rpc.jsonrpc.router
    router.register_function(_handle_system_info, "host.system_info")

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

    # TODO: Should I have preflight register its controllers?
    rpc.register_controller(
        controller=PreflightRPC(
            repository=app.datastore.preflight,
        ),
    )
    rpc.register_controller(
        controller=mechanical_home.rpc.MechanicalHomeRPC(
            create_service=app.preflight.mechanical_home,
        ),
    )
    rpc.register_controller(
        controller=visual_home.rpc.VisualHomeRPC(
            create_service=app.preflight.visual_home,
        ),
    )


def _handle_system_info() -> system_info.SystemInfo:
    return system_info.system_info()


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
