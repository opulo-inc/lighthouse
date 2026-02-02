# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass
from typing import Final, Literal

from glimmer.common.schema import Schema
from glimmer.dogfood.app import job
from glimmer.dogfood.app.preflight.check import CheckSavedEvent, CheckSavedEventSubscriber, Outcome
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.store import NotFoundError

from . import model as m
from .service import Service


def setup(
    *,
    rpc: rpc.Registrar,
    create_service: Callable[[], Service],
    on_check_saved: CheckSavedEventSubscriber,
):
    rpc.register(
        controller=Controller(create_service=create_service),
    )

    def handle_saved(event: CheckSavedEvent):
        if not isinstance(event.check, m.Check):
            return

        rpc.notify(
            "preflight.review",
            [Check.from_model(event.check)],
        )

    on_check_saved(handle_saved)


@rpc.controller(prefix="preflight.review")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    create_service: Final[Callable[[], Service]]

    @property
    def service(self) -> Service:
        return self.create_service()

    @rpc.method
    async def get(self) -> Check | None:
        with suppress(NotFoundError):
            return Check.from_model(self.service.get())
        return None

    @rpc.method
    def start(self) -> Check:
        check = self.service.start()
        return Check.from_model(check)

    @rpc.method
    def move_to_park(self) -> Check:
        check = self.service.move_to_park()
        return Check.from_model(check)

    @rpc.method
    def view_item(self, key: m.ViewableItemKey) -> Check:
        check = self.service.view_item(key)
        return Check.from_model(check)

    @rpc.method
    def confirm(self) -> Check:
        check = self.service.confirm()
        return Check.from_model(check)


class Check(Schema, frozen=True):
    job: job.rpc.Job
    state: m.State
    current_view: m.View | None
    current_key: m.ViewableItemKey | None
    current_item: (
        Literal["visual_home"] | Literal["bottom_camera"] | job.rpc.Feeder | job.rpc.Fiducial | job.rpc.Placement | None
    )
    calibration_info: m.CalibrationInfo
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
            calibration_info=review.calibration_info,
            is_done=review.is_done,
            outcome=review.outcome,
        )
