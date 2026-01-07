# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common import system_info
from glimmer.common.jsonrpc.messages import Notification

from ..app.app import App
from ..app.job import rpc_schema as job_schema
from ..app.setup_job.rpc import SetupJobRPC
from .service import RPCServerService


def register_controllers(app: App, rpc: RPCServerService):
    router = rpc.jsonrpc.router
    router.register_function(handle_system_info, "host.system_info")

    def handle_job_changed():
        rpc.notify(
            Notification(
                method="datastore.job",
                params=dict(
                    job=job_schema.Job.from_model(app.datastore.job.get()),
                ),
            )
        )
        pass

    app.datastore.job.add_listener(handle_job_changed)

    controller = SetupJobRPC(repository=app.datastore.job)
    router.register_function(controller.set_board_enabled, "setup_job.set_board_enabled")
    router.register_function(controller.set_feeder_enabled, "setup_job.set_feeder_enabled")
    router.register_function(controller.set_feeder_part, "setup_job.set_feeder_part")
    router.register_function(controller.set_feeder_pick_xyz, "setup_job.set_feeder_pick_xyz")
    router.register_function(controller.set_fiducial_enabled, "setup_job.set_fiducial_enabled")
    router.register_function(controller.set_placement_enabled, "setup_job.set_placement_enabled")


def handle_system_info() -> system_info.SystemInfo:
    return system_info.system_info()
