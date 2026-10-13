# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from contextlib import suppress
from dataclasses import dataclass
from typing import Literal

from glimmer.common.schema import Schema
from glimmer.dogfood.app.checks import (
    Outcome,
    bottom_camera,
    mechanical_home,
    primary_nozzle,
    secondary_nozzle,
    visual_home,
)
from glimmer.dogfood.app.service_context import IServiceContext, create_child
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.store import DoesNotExistError

from . import basic_settings, camera_connection, machine_connection
from . import model as m
from .service import IReadOnlyService, Service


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
                notify(SetupWizard.from_model(svc.get()))

            def handle_changed(wizard: m.SetupWizard):
                notify(SetupWizard.from_model(wizard))

            return svc.on_changed(handle_changed)

    @rpc.method
    async def get(self) -> SetupWizard | None:
        with self.ro_ctx() as svc, suppress(DoesNotExistError):
            return SetupWizard.from_model(svc.get())

    @rpc.method
    def cancel(self) -> None:
        with self.ctx() as svc:
            svc.cancel()


class SetupWizard(Schema, frozen=True):
    current_step: str | None
    steps: Sequence[Step]
    outcome: m.Outcome
    is_cancelled: bool
    is_completed: bool
    is_done: bool

    @classmethod
    def from_model(cls, model: m.SetupWizard):
        current_step = model.current_step

        return cls(
            current_step=current_step.NAME if current_step is not None else None,
            steps=[
                Step.from_model(
                    model=step,
                    is_current=step is current_step,
                )
                for step in model.steps
            ],
            outcome=model.outcome,
            is_cancelled=model.is_cancelled,
            is_completed=model.is_completed,
            is_done=model.is_done,
        )


class Step(Schema, frozen=True):
    name: str
    state: Literal["in_progress"] | Outcome

    @classmethod
    def from_model(cls, model: m.Step, *, is_current: bool):
        if is_current:
            state = "in_progress"
        else:
            state = model.outcome

        return cls.model_construct(
            name=model.NAME,
            state=state,
        )


SetupWizard.model_rebuild()
Step.model_rebuild()
