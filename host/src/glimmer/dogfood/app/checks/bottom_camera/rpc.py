# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec3
from glimmer.common.schema import Schema
from glimmer.dogfood.app.checks import measurement
from glimmer.dogfood.common import rpc

from . import model as m
from .service import Service


@rpc.controller(prefix="bottom_camera")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    prefix: Final[str | None] = None
    rpcsvc: Final[rpc.IService]
    svc: Final[Service]

    def __post_init__(self):
        def notify_changed(check: m.Check):
            self.rpcsvc.notify(
                rpc.join_prefix(self.prefix, "bottom_camera"),
                Check.from_model(check),
            )

        self.svc.on_changed(notify_changed)

    @rpc.method
    async def get(self) -> Check:
        return Check.from_model(self.svc.get())

    @rpc.method
    def start(self) -> Check:
        check = self.svc.start()
        return Check.from_model(check)

    @rpc.method
    def move_to_initial(self) -> Check:
        check = self.svc.move_to_initial()
        return Check.from_model(check)

    @rpc.method
    def measure_position(self) -> Check:
        check = self.svc.measure_position()
        return Check.from_model(check)

    @rpc.method
    def adjust_position(self, *, position: Vec3) -> Check:
        check = self.svc.adjust_position(position)
        return Check.from_model(check)

    @rpc.method
    def adjust_options(self, *, options: measurement.NozzleOptions) -> Check:
        check = self.svc.adjust_options(options)
        return Check.from_model(check)

    @rpc.method
    def confirm_measured_position(self) -> Check:
        check = self.svc.confirm_measured_position()
        return Check.from_model(check)

    @rpc.method
    def confirm_manual_position(self) -> Check:
        check = self.svc.confirm_manual_position()
        return Check.from_model(check)

    @rpc.method
    def measure_pixels_per_mm(self) -> Check:
        check = self.svc.measure_pixels_per_mm()
        return Check.from_model(check)

    @rpc.method
    def confirm_measured_pixels_per_mm(self) -> Check:
        check = self.svc.confirm_measured_pixels_per_mm()
        return Check.from_model(check)

    @rpc.method
    def confirm_manual_pixels_per_mm(self) -> Check:
        check = self.svc.confirm_manual_pixels_per_mm()
        return Check.from_model(check)

    @rpc.method
    def skip(self) -> Check:
        check = self.svc.skip()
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
    outcome: m.StepOutcome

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
