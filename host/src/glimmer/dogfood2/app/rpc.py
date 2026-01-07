# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common import system_info
from glimmer.common.jsonrpc.messages import Notification
from glimmer.dogfood2.app.setup_job.rpc import SetupJobRPC
from glimmer.dogfood2.rpc.routing import register_controller
from glimmer.dogfood2.rpc.service import RPCServerService

from .app import App
from .job import rpc_schema as job_schema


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

    controller = SetupJobRPC(repository=app.datastore.job)
    register_controller(controller, router=router)


def _handle_system_info() -> system_info.SystemInfo:
    return system_info.system_info()


def _setup_channels(app: App, rpc: RPCServerService):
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
