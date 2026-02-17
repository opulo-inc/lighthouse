# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.dogfood.app import App, flight, job, preflight
from glimmer.dogfood.common import rpc

from . import app as app_rpc
from . import cameraio as cameraio_rpc


def setup(app: App, rpc: rpc.Service):
    log = rpc.core.log

    rpc.register(
        app_rpc.AppController(app=app),
    )

    rpc.register(
        cameraio_rpc.Controller(cameraio=app.cameraio),
    )

    rpc.register(
        job.rpc.Controller(
            create_service=lambda: app.job,
        )
    )

    for controller in preflight.rpc.create_controllers(create_service=lambda: app.preflight):
        rpc.register(controller)

    rpc.register(
        flight.rpc.Controller(
            runner=app.flight_runner,
        )
    )

    log.debug("rpc setup, methods: ")
    for k in sorted(rpc.core.routes.keys()):
        log.debug(f" - {k}")
    log.debug("notifiers: ")
    for k in sorted(rpc.core.notifiers.names):
        log.debug(f" - {k}")
