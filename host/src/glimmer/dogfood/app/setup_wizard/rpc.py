# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from contextlib import suppress
from dataclasses import dataclass

from glimmer.dogfood.app.checks import (
    bottom_camera,
    mechanical_home,
    primary_nozzle,
    secondary_nozzle,
    visual_home,
)
from glimmer.dogfood.app.service_context import IServiceContext, create_child
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.store import DoesNotExistError
from glimmer.dogfood.common.wizard.rpc import Wizard

from . import basic_settings, camera_connection, machine_connection
from .service import IReadOnlyService, Service, SetupWizard


def create_controllers(
    *,
    ctx: IServiceContext[Service],
    ro_ctx: IServiceContext[IReadOnlyService],
):
    yield Controller(
        ctx=ctx,
        ro_ctx=ro_ctx,
    )
    yield machine_connection.rpc.Controller(
        ctx=create_child(ctx, lambda svc: svc.machine_connection),
        ro_ctx=create_child(ro_ctx, lambda svc: svc.machine_connection),
    )
    yield camera_connection.rpc.Controller(
        ctx=create_child(ctx, lambda svc: svc.camera_connection),
        ro_ctx=create_child(ro_ctx, lambda svc: svc.camera_connection),
    )
    yield basic_settings.rpc.Controller(
        ctx=create_child(ctx, lambda svc: svc.basic_settings),
        ro_ctx=create_child(ro_ctx, lambda svc: svc.basic_settings),
    )
    yield mechanical_home.rpc.Controller(
        ctx=create_child(ctx, lambda svc: svc.mechanical_home),
        ro_ctx=create_child(ro_ctx, lambda svc: svc.mechanical_home),
    )
    yield visual_home.rpc.Controller(
        ctx=create_child(ctx, lambda svc: svc.visual_home),
        ro_ctx=create_child(ro_ctx, lambda svc: svc.visual_home),
    )
    yield primary_nozzle.rpc.Controller(
        ctx=create_child(ctx, lambda svc: svc.primary_nozzle),
        ro_ctx=create_child(ro_ctx, lambda svc: svc.primary_nozzle),
    )
    yield bottom_camera.rpc.Controller(
        ctx=create_child(ctx, lambda svc: svc.bottom_camera),
        ro_ctx=create_child(ro_ctx, lambda svc: svc.bottom_camera),
    )
    yield secondary_nozzle.rpc.Controller(
        ctx=create_child(ctx, lambda svc: svc.secondary_nozzle),
        ro_ctx=create_child(ro_ctx, lambda svc: svc.secondary_nozzle),
    )


@rpc.controller()
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    ctx: IServiceContext[Service]
    ro_ctx: IServiceContext[IReadOnlyService]

    @rpc.notifier
    def changed(self, notify):
        with self.ro_ctx() as svc:
            with suppress(DoesNotExistError):
                notify(Wizard.from_model(svc.get()))

            def handle_changed(wizard: SetupWizard):
                notify(Wizard.from_model(wizard))

            return svc.on_changed(handle_changed)

    @rpc.method
    async def get(self) -> Wizard | None:
        with self.ro_ctx() as svc, suppress(DoesNotExistError):
            return Wizard.from_model(svc.get())

    @rpc.method
    def cancel(self) -> None:
        with self.ctx() as svc:
            svc.cancel()
