# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common import system_info
from glimmer.common.jsonrpc.messages import Notification
from glimmer.dogfood2.common.rpc import RPCServerService

from .app import App
from .job import rpc_schema as job_schema
from .preflight import rpc_schema as preflight_schema
from .preflight.mechanical_home.rpc import MechanicalHomeRPC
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


def _setup_controllers(app: App, rpc: RPCServerService):
    router = rpc.jsonrpc.router
    router.register_function(_handle_system_info, "host.system_info")

    rpc.register_controller(
        SetupJobRPC(
            repository=app.datastore.job,
        ),
    )
    rpc.register_controller(
        controller=PreflightRPC(
            repository=app.datastore.preflight,
        ),
    )
    rpc.register_controller(
        controller=MechanicalHomeRPC(
            create_service=app.preflight.mechanical_home,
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
                    preflight=preflight_schema.Preflight.from_model(app.datastore.preflight.get()),
                ),
            )
        )

    app.datastore.preflight.add_listener(handle_preflight_changed)
