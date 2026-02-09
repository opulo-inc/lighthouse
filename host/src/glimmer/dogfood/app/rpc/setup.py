# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.dogfood.app import App, flight, job, preflight
from glimmer.dogfood.common import rpc

from . import app as app_rpc
from . import cameraio as cameraio_rpc


def setup(app: App, rpc: rpc.Service):
    log = rpc.log

    app_rpc.setup(app=app, rpc=rpc)
    cameraio_rpc.setup(cameraio=app.cameraio, rpc=rpc)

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
