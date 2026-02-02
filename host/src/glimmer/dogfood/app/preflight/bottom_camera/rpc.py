# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec3
from glimmer.common.schema import Schema
from glimmer.dogfood.app.preflight import measurement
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
        controller=Controller(
            create_service=create_service,
        ),
    )

    def handle_saved(event: CheckSavedEvent):
        if not isinstance(event.check, m.Check):
            return

        rpc.notify(
            "preflight.bottom_camera",
            [Check.from_model(event.check)],
        )

    on_check_saved(handle_saved)


@rpc.controller(prefix="preflight.bottom_camera")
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
    def move_to_initial(self) -> Check:
        check = self.service.move_to_initial()
        return Check.from_model(check)

    @rpc.method
    def measure_position(self) -> Check:
        check = self.service.measure_position()
        return Check.from_model(check)

    @rpc.method
    def adjust_position(self, *, position: Vec3) -> Check:
        check = self.service.adjust_position(position)
        return Check.from_model(check)

    @rpc.method
    def adjust_options(self, *, options: measurement.NozzleOptions) -> Check:
        check = self.service.adjust_options(options)
        return Check.from_model(check)

    @rpc.method
    def confirm_measured_position(self) -> Check:
        check = self.service.confirm_measured_position()
        return Check.from_model(check)

    @rpc.method
    def confirm_manual_position(self) -> Check:
        check = self.service.confirm_manual_position()
        return Check.from_model(check)

    @rpc.method
    def measure_pixels_per_mm(self) -> Check:
        check = self.service.measure_pixels_per_mm()
        return Check.from_model(check)

    @rpc.method
    def confirm_measured_pixels_per_mm(self) -> Check:
        check = self.service.confirm_measured_pixels_per_mm()
        return Check.from_model(check)

    @rpc.method
    def confirm_manual_pixels_per_mm(self) -> Check:
        check = self.service.confirm_manual_pixels_per_mm()
        return Check.from_model(check)

    @rpc.method
    def skip(self) -> Check:
        check = self.service.skip()
        return Check.from_model(check)


class Check(Schema, frozen=True):
    state: m.State

    initial_position: Vec3
    initial_pixels_per_mm: float

    position: Vec3
    pixels_per_mm: float

    options: measurement.NozzleOptions
    position_result: measurement.rpc.XYResult | None
    pixels_per_mm_result: measurement.rpc.ScalarResult | None

    is_done: bool
    outcome: Outcome

    @classmethod
    def from_model(cls, check: m.Check):
        return cls(
            state=check.state,
            initial_position=check.initial_position,
            initial_pixels_per_mm=check.initial_pixels_per_mm,
            position=check.position,
            pixels_per_mm=check.pixels_per_mm,
            options=check.options,
            position_result=measurement.rpc.to_schema(check.position_result),
            pixels_per_mm_result=measurement.rpc.to_schema(check.pixels_per_mm_result),
            is_done=check.is_done,
            outcome=check.outcome,
        )


Check.model_rebuild()
