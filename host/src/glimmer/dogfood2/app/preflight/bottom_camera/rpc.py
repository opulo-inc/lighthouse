# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec3
from glimmer.common.schema import Schema
from glimmer.dogfood2.app.preflight import measurement
from glimmer.dogfood2.app.preflight.check import Outcome
from glimmer.dogfood2.common import rpc

from . import model as m
from .service import Repository, Service


def setup(
    *,
    rpc: rpc.Registrar,
    repository: Repository,
    create_service: Callable[[], Service],
):
    rpc.register(
        controller=Controller(
            create_service=create_service,
        ),
    )

    def handle_changed():
        rpc.notify(
            "preflight.bottom_camera",
            dict(
                bottom_camera=Check.from_model(repository.get()),
            ),
        )

    repository.add_listener(handle_changed)


@rpc.controller(prefix="preflight.bottom_camera")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    create_service: Final[Callable[[], Service]]

    @property
    def service(self) -> Service:
        return self.create_service()

    @rpc.method
    def get(self) -> Check:
        check = self.service.check.get()
        return Check.from_model(check)

    @rpc.method
    def start(self) -> Check:
        self.service.start()
        return self.get()

    @rpc.method
    def move_to_initial(self) -> Check:
        self.service.move_to_initial()
        return self.get()

    @rpc.method
    def measure_position(self) -> Check:
        self.service.measure_position()
        return self.get()

    @rpc.method
    def adjust_position(self, *, position: Vec3) -> Check:
        self.service.adjust_position(position)
        return self.get()

    @rpc.method
    def adjust_options(self, *, options: measurement.NozzleOptions) -> Check:
        self.service.adjust_options(options)
        return self.get()

    @rpc.method
    def confirm_measured_position(self) -> Check:
        self.service.confirm_measured_position()
        return self.get()

    @rpc.method
    def confirm_manual_position(self) -> Check:
        self.service.confirm_manual_position()
        return self.get()

    @rpc.method
    def measure_pixels_per_mm(self) -> Check:
        self.service.measure_pixels_per_mm()
        return self.get()

    @rpc.method
    def confirm_measured_pixels_per_mm(self) -> Check:
        self.service.confirm_measured_pixels_per_mm()
        return self.get()

    @rpc.method
    def confirm_manual_pixels_per_mm(self) -> Check:
        self.service.confirm_manual_pixels_per_mm()
        return self.get()

    @rpc.method
    def skip(self) -> Check:
        self.service.skip()
        return self.get()


class Check(Schema, frozen=True):
    state: m.State

    initial_position: Vec3
    initial_pixels_per_mm: float

    position: Vec3
    pixels_per_mm: float

    options: measurement.NozzleOptions
    position_result: measurement.rpc.XYResult | None
    position_result_image_url: str | None
    pixels_per_mm_result: measurement.rpc.ScalarResult | None
    pixels_per_mm_result_image_url: str | None

    is_done: bool
    outcome: Outcome

    @classmethod
    def from_model(
        cls,
        check: m.Check,
        *,
        position_result_image_url: str | None = None,
        pixels_per_mm_result_image_url: str | None = None,
    ):
        return cls(
            state=check.state,
            initial_position=check.initial_position,
            initial_pixels_per_mm=check.initial_pixels_per_mm,
            position=check.position,
            pixels_per_mm=check.pixels_per_mm,
            options=check.options,
            position_result=measurement.rpc.to_schema(check.position_result),
            position_result_image_url=position_result_image_url,
            pixels_per_mm_result=measurement.rpc.to_schema(check.pixels_per_mm_result),
            pixels_per_mm_result_image_url=pixels_per_mm_result_image_url,
            is_done=check.is_done,
            outcome=check.outcome,
        )


Check.model_rebuild()
