# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.dogfood.app import App, feeders, flight, job, projects, settings, wizards
from glimmer.dogfood.app.flows import (
    bottom_camera,
    mechanical_home,
    primary_nozzle,
    secondary_nozzle,
    setup_photon_feeder,
    setup_strip_feeder,
    visual_home,
)
from glimmer.dogfood.app.preflight import boards as preflight_boards
from glimmer.dogfood.app.preflight import feeders as preflight_feeders
from glimmer.dogfood.app.preflight import review as preflight_review
from glimmer.dogfood.app.setup_wizard import basic_settings as setup_basic_settings
from glimmer.dogfood.app.setup_wizard import camera_connection as setup_camera_connection
from glimmer.dogfood.app.setup_wizard import machine_connection as setup_machine_connection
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
        settings.rpc.Controller(
            rpcsvc=rpcsvc,
            svc=app.services.settings,
            autoconfig=app.services.autoconfig,
        ),
    )

    rpcsvc.register(projects.rpc.Controller(rpcsvc=rpcsvc, svc=app.services.projects))
    rpcsvc.register(job.rpc.Controller(rpcsvc=rpcsvc, svc=app.services.job))

    feeders.rpc.setup(rpcsvc=rpcsvc, svc=app.services.feeders)

    rpcsvc.register(wizards.rpc.Controller(rpcsvc=rpcsvc, svc=app.services.wizards))

    rpcsvc.register(
        setup_machine_connection.rpc.Controller(
            rpcsvc=rpcsvc,
            svc=app.services.flows.machine_connection,
        )
    )
    rpcsvc.register(
        setup_camera_connection.rpc.Controller(
            rpcsvc=rpcsvc,
            svc=app.services.flows.camera_connection,
        )
    )
    rpcsvc.register(
        setup_basic_settings.rpc.Controller(
            rpcsvc=rpcsvc,
            svc=app.services.flows.basic_settings,
        )
    )

    preflight_boards.rpc.setup(
        rpcsvc=rpcsvc,
        svc=app.services.flows.preflight_boards,
    )
    rpcsvc.register(
        preflight_feeders.rpc.Controller(
            rpcsvc=rpcsvc,
            svc=app.services.flows.preflight_feeders,
        )
    )
    rpcsvc.register(
        preflight_review.rpc.Controller(
            rpcsvc=rpcsvc,
            svc=app.services.flows.preflight_review,
        )
    )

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
            svc=app.services.flows.mechanical_home,
        ),
    )
    rpcsvc.register(
        visual_home.rpc.Controller(
            rpcsvc=rpcsvc,
            svc=app.services.flows.visual_home,
        ),
    )
    rpcsvc.register(
        primary_nozzle.rpc.Controller(
            rpcsvc=rpcsvc,
            svc=app.services.flows.primary_nozzle,
        ),
    )
    rpcsvc.register(
        secondary_nozzle.rpc.Controller(
            rpcsvc=rpcsvc,
            svc=app.services.flows.secondary_nozzle,
        ),
    )
    rpcsvc.register(
        bottom_camera.rpc.Controller(
            rpcsvc=rpcsvc,
            svc=app.services.flows.bottom_camera,
        ),
    )
    rpcsvc.register(
        setup_photon_feeder.rpc.Controller(
            rpcsvc=rpcsvc,
            svc=app.services.flows.setup_photon_feeder,
        )
    )
    rpcsvc.register(
        setup_strip_feeder.rpc.Controller(
            rpcsvc=rpcsvc,
            svc=app.services.flows.setup_strip_feeder,
        )
    )

    log.debug("rpc setup, methods: ")
    for k in sorted(rpcsvc.core.routes.keys()):
        log.debug(f" - {k}")
