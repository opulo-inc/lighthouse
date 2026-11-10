# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.dogfood.app import App, feeders, flight, job, preflight, projects, settings, setup_wizard
from glimmer.dogfood.app.flows import (
    bottom_camera,
    mechanical_home,
    primary_nozzle,
    secondary_nozzle,
    setup_photon_feeder,
    visual_home,
)
from glimmer.dogfood.common import rpc

from . import app as app_rpc
from . import cameraio as cameraio_rpc


def setup(app: App, rpcsvc: rpc.Service):
    log = rpcsvc.core.log

    rpcsvc.register(
        app_rpc.AppController(app=app, rpcsvc=rpcsvc),
    )

    rpcsvc.register(
        cameraio_rpc.Controller(rpcsvc=rpcsvc, cameraio=app.cameraio),
    )

    rpcsvc.register(
        settings.rpc.Controller(rpcsvc=rpcsvc, svc=app.services.settings),
    )

    rpcsvc.register(projects.rpc.Controller(rpcsvc=rpcsvc, svc=app.services.projects))
    rpcsvc.register(job.rpc.Controller(rpcsvc=rpcsvc, svc=app.services.job))

    feeders.rpc.setup(rpcsvc=rpcsvc, svc=app.services.feeders)
    setup_wizard.rpc.setup(rpcsvc=rpcsvc, svc=app.services.setup_wizard)
    preflight.rpc.setup(rpcsvc=rpcsvc, svc=app.services.preflight)

    rpcsvc.register(
        flight.rpc.Controller(
            rpcsvc=rpcsvc,
            svc=app.services.flight,
            ap=app.services.autopilot,
        )
    )

    rpcsvc.register(
        mechanical_home.rpc.Controller(
            rpcsvc=rpcsvc,
            svc=app.services.mechanical_home,
        ),
    )
    rpcsvc.register(
        visual_home.rpc.Controller(
            rpcsvc=rpcsvc,
            svc=app.services.visual_home,
        ),
    )
    rpcsvc.register(
        primary_nozzle.rpc.Controller(
            rpcsvc=rpcsvc,
            svc=app.services.primary_nozzle,
        ),
    )
    rpcsvc.register(
        secondary_nozzle.rpc.Controller(
            rpcsvc=rpcsvc,
            svc=app.services.secondary_nozzle,
        ),
    )
    rpcsvc.register(
        bottom_camera.rpc.Controller(
            rpcsvc=rpcsvc,
            svc=app.services.bottom_camera,
        ),
    )
    rpcsvc.register(
        setup_photon_feeder.rpc.Controller(
            rpcsvc=rpcsvc,
            svc=app.services.setup_photon_feeder,
        )
    )

    log.debug("rpc setup, methods: ")
    for k in sorted(rpcsvc.core.routes.keys()):
        log.debug(f" - {k}")
