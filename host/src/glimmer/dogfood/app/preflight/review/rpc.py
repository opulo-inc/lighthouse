# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from contextlib import suppress
from dataclasses import dataclass
from typing import Final, Literal

from glimmer.common.geometry.vec2 import Vec2
from glimmer.common.schema import Schema
from glimmer.dogfood.app import job
from glimmer.dogfood.app.preflight.check import Outcome
from glimmer.dogfood.app.service_context import IServiceContext
from glimmer.dogfood.app.settings import SimplifiedSettings
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.store import DoesNotExistError

from . import model as m
from .service import IReadOnlyService, Service


@rpc.controller(prefix="preflight.review")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    ctx: Final[IServiceContext[Service]]
    ro_ctx: Final[IServiceContext[IReadOnlyService]]

    @rpc.notifier
    def changed(self, notify):
        with self.ro_ctx() as svc:
            with suppress(DoesNotExistError):
                notify(Check.from_model(svc.get()))

            def handle_changed(check):
                notify(Check.from_model(check))

            return svc.on_changed(handle_changed)

    @rpc.method
    async def get(self) -> Check | None:
        with self.ro_ctx() as svc, suppress(DoesNotExistError):
            return Check.from_model(svc.get())
        return None

    @rpc.method
    def start(self) -> Check:
        with self.ctx() as svc:
            check = svc.start()
        return Check.from_model(check)

    @rpc.method
    def move_to_park(self) -> Check:
        with self.ctx() as svc:
            check = svc.move_to_park()
        return Check.from_model(check)

    @rpc.method
    def view_item(self, key: m.ViewableItemKey) -> Check:
        with self.ctx() as svc:
            check = svc.view_item(key)
        return Check.from_model(check)

    @rpc.method
    def confirm(self) -> Check:
        with self.ctx() as svc:
            check = svc.confirm()
        return Check.from_model(check)


class Check(Schema, frozen=True):
    job: job.rpc.Job
    state: m.State
    current_view: m.View | None
    current_key: m.ViewableItemKey | None
    current_item: (
        Literal["visual_home"] | Literal["bottom_camera"] | job.rpc.Feeder | job.rpc.Fiducial | job.rpc.Placement | None
    )
    settings: CalibrationSettings
    is_done: bool
    outcome: Outcome

    @classmethod
    def from_model(cls, review: m.Check):
        # It's somewhat wasteful to duplicate the information that's in `job` and copy it over to `current_item`, but
        # it makes the client's life easier.
        # TODO: Maybe have job.rpc.from_model() to handle any of job.rpc's types?
        match review.current_item:
            case job.Feeder() as feeder:
                current_item = job.rpc.Feeder.from_model(feeder)
            case job.Fiducial() as fiducial:
                current_item = job.rpc.Fiducial.from_model(fiducial)
            case job.Placement() as placement:
                current_item = job.rpc.Placement.from_model(placement)
            case str() | None as current_item:
                pass

        return cls(
            job=job.rpc.Job.from_model(review.job),
            state=review.state,
            current_view=review.current_view,
            current_key=review.current_key,
            current_item=current_item,
            settings=CalibrationSettings.from_model(review.settings),
            is_done=review.is_done,
            outcome=review.outcome,
        )


class CalibrationSettings(Schema, frozen=True):
    nominal_homing_fiducial_position: Vec2 = Vec2()
    bottom_camera_position: Vec2 = Vec2()
    bottom_camera_pixels_per_mm: float = 0
    bottom_camera_focal_z: float = 0
    left_nozzle_offset: Vec2 = Vec2()
    right_nozzle_offset: Vec2 = Vec2()
    workplane_z: float = 0

    @classmethod
    def from_model(cls, settings: SimplifiedSettings):
        return cls(
            nominal_homing_fiducial_position=settings.nominal_homing_fiducial_position,
            bottom_camera_position=settings.bottom_camera_position,
            bottom_camera_pixels_per_mm=settings.bottom_camera_pixels_per_mm,
            bottom_camera_focal_z=settings.bottom_camera_focal_z,
            left_nozzle_offset=settings.left_nozzle_offset,
            right_nozzle_offset=settings.right_nozzle_offset,
            workplane_z=settings.workplane_z,
        )
