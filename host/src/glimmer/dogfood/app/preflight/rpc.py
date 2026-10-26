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

from . import (
    boards,
    feeders,
    review,
)
from . import service as s
from .service import Service


def setup(
    rpcsvc: rpc.IService,
    svc: Service,
):
    rpcsvc.register(
        Controller(rpcsvc=rpcsvc, svc=svc),
    )
    rpcsvc.register(
        mechanical_home.rpc.Controller(
            prefix="preflight",
            rpcsvc=rpcsvc,
            svc=svc.mechanical_home,
        ),
        prefix="preflight",
    )
    rpcsvc.register(
        visual_home.rpc.Controller(
            prefix="preflight",
            rpcsvc=rpcsvc,
            svc=svc.visual_home,
        ),
        prefix="preflight",
    )
    rpcsvc.register(
        primary_nozzle.rpc.Controller(
            prefix="preflight",
            rpcsvc=rpcsvc,
            svc=svc.primary_nozzle,
        ),
        prefix="preflight",
    )
    rpcsvc.register(
        bottom_camera.rpc.Controller(
            prefix="preflight",
            rpcsvc=rpcsvc,
            svc=svc.bottom_camera,
        ),
        prefix="preflight",
    )
    rpcsvc.register(
        secondary_nozzle.rpc.Controller(
            prefix="preflight",
            rpcsvc=rpcsvc,
            svc=svc.secondary_nozzle,
        ),
        prefix="preflight",
    )

    feeders.rpc.setup(rpcsvc=rpcsvc, svc=svc.check_feeders, prefix="preflight")
    boards.rpc.setup(rpcsvc=rpcsvc, svc=svc.boards, prefix="preflight")

    rpcsvc.register(
        review.rpc.Controller(
            rpcsvc=rpcsvc,
            svc=svc.review,
            prefix="preflight",
        ),
        prefix="preflight",
    )


@rpc.controller(prefix="preflight")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    rpcsvc: rpc.IService
    svc: Service

    def __post_init__(self):
        def notify_changed(wizard: s.PreflightWizard):
            self.rpcsvc.notify("preflight", Wizard.from_model(wizard))

        notify_changed(self.svc.get())
        self.svc.on_changed(notify_changed)

    @rpc.method
    async def get(self) -> Wizard | None:
        return Wizard.from_model(self.svc.get())

    @rpc.method
    def cancel(self) -> None:
        self.svc.cancel()
