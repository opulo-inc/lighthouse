# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.dogfood.app import App, flight, job, preflight, projects, service_context, settings, setup_wizard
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
        settings.rpc.Controller(
            ctx=service_context.create_child(app.context, lambda services: services.settings),
            ro_ctx=service_context.create_child(app.readonly_context, lambda services: services.settings),
        ),
    )

    for controller in setup_wizard.rpc.create_controllers(
        ctx=service_context.create_child(app.context, lambda services: services.setup_wizard),
        ro_ctx=service_context.create_child(app.readonly_context, lambda services: services.setup_wizard),
    ):
        rpc.register(controller, prefix="setup_wizard")

    rpc.register(
        projects.rpc.Controller(
            ctx=service_context.create_child(app.context, lambda services: services.projects),
            ro_ctx=service_context.create_child(app.readonly_context, lambda services: services.projects),
        )
    )

    rpc.register(
        job.rpc.Controller(
            ctx=service_context.create_child(app.context, lambda services: services.job),
            ro_ctx=service_context.create_child(app.readonly_context, lambda services: services.job),
        ),
    )

    for controller in preflight.rpc.create_controllers(
        ctx=service_context.create_child(app.context, lambda services: services.preflight),
        ro_ctx=service_context.create_child(app.readonly_context, lambda services: services.preflight),
    ):
        rpc.register(controller, prefix="preflight")

    rpc.register(
        flight.rpc.Controller(
            ctx=service_context.create_child(app.context, lambda services: services.flight),
            ro_ctx=service_context.create_child(app.readonly_context, lambda services: services.flight),
            ap_ctx=service_context.create_child(app.context, lambda services: services.autopilot),
            ro_ap_ctx=service_context.create_child(app.readonly_context, lambda services: services.autopilot),
        )
    )

    log.debug("rpc setup, methods: ")
    for k in sorted(rpc.core.routes.keys()):
        log.debug(f" - {k}")
    log.debug("notifiers: ")
    for k in sorted(rpc.core.notifiers.names):
        log.debug(f" - {k}")
