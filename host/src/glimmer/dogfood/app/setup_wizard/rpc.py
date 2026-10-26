# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

from glimmer.dogfood.app.checks import (
    bottom_camera,
    mechanical_home,
    primary_nozzle,
    secondary_nozzle,
    visual_home,
)
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.wizard.rpc import Wizard

from . import basic_settings, camera_connection, machine_connection
from .service import Service, SetupWizard


def setup(
    rpcsvc: rpc.IService,
    svc: Service,
):
    rpcsvc.register(Controller(rpcsvc=rpcsvc, svc=svc))
    rpcsvc.register(
        machine_connection.rpc.Controller(
            prefix="setup_wizard",
            rpcsvc=rpcsvc,
            svc=svc.machine_connection,
        ),
        prefix="setup_wizard",
    )
    rpcsvc.register(
        camera_connection.rpc.Controller(
            prefix="setup_wizard",
            rpcsvc=rpcsvc,
            svc=svc.camera_connection,
        ),
        prefix="setup_wizard",
    )
    rpcsvc.register(
        basic_settings.rpc.Controller(
            prefix="setup_wizard",
            rpcsvc=rpcsvc,
            svc=svc.basic_settings,
        ),
        prefix="setup_wizard",
    )
    rpcsvc.register(
        mechanical_home.rpc.Controller(
            prefix="setup_wizard",
            rpcsvc=rpcsvc,
            svc=svc.mechanical_home,
        ),
        prefix="setup_wizard",
    )
    rpcsvc.register(
        visual_home.rpc.Controller(
            prefix="setup_wizard",
            rpcsvc=rpcsvc,
            svc=svc.visual_home,
        ),
        prefix="setup_wizard",
    )
    rpcsvc.register(
        primary_nozzle.rpc.Controller(
            prefix="setup_wizard",
            rpcsvc=rpcsvc,
            svc=svc.primary_nozzle,
        ),
        prefix="setup_wizard",
    )
    rpcsvc.register(
        bottom_camera.rpc.Controller(
            prefix="setup_wizard",
            rpcsvc=rpcsvc,
            svc=svc.bottom_camera,
        ),
        prefix="setup_wizard",
    )
    rpcsvc.register(
        secondary_nozzle.rpc.Controller(
            prefix="setup_wizard",
            rpcsvc=rpcsvc,
            svc=svc.secondary_nozzle,
        ),
        prefix="setup_wizard",
    )


@rpc.controller(prefix="setup_wizard")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    rpcsvc: rpc.IService
    svc: Service

    def __post_init__(self):
        def notify_changed(wizard: SetupWizard):
            self.rpcsvc.notify("setup_wizard", Wizard.from_model(wizard))

        self.svc.on_changed(notify_changed)

    @rpc.method
    async def get(self) -> Wizard | None:
        return Wizard.from_model(self.svc.get())

    @rpc.method
    def cancel(self) -> None:
        self.svc.cancel()
