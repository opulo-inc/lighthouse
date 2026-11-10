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


@rpc.controller(prefix="flows.bottom_camera")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    rpcsvc: Final[rpc.IService]
    svc: Final[Service]

    def __post_init__(self):
        def notify_changed(flow: m.Flow):
            self.rpcsvc.notify(
                "flows.bottom_camera",
                Flow.from_model(flow),
            )

        self.svc.on_changed(notify_changed)

    @rpc.method
    async def get(self) -> Flow:
        return Flow.from_model(self.svc.get())

    @rpc.method
    def start(self) -> Flow:
        flow = self.svc.start()
        return Flow.from_model(flow)

    @rpc.method
    def move_to_initial(self) -> Flow:
        flow = self.svc.move_to_initial()
        return Flow.from_model(flow)

    @rpc.method
    def measure_position(self) -> Flow:
        flow = self.svc.measure_position()
        return Flow.from_model(flow)

    @rpc.method
    def adjust_position(self, *, position: Vec3) -> Flow:
        flow = self.svc.adjust_position(position)
        return Flow.from_model(flow)

    @rpc.method
    def adjust_options(self, *, options: measurement.NozzleOptions) -> Flow:
        flow = self.svc.adjust_options(options)
        return Flow.from_model(flow)

    @rpc.method
    def confirm_measured_position(self) -> Flow:
        flow = self.svc.confirm_measured_position()
        return Flow.from_model(flow)

    @rpc.method
    def confirm_manual_position(self) -> Flow:
        flow = self.svc.confirm_manual_position()
        return Flow.from_model(flow)

    @rpc.method
    def measure_pixels_per_mm(self) -> Flow:
        flow = self.svc.measure_pixels_per_mm()
        return Flow.from_model(flow)

    @rpc.method
    def confirm_measured_pixels_per_mm(self) -> Flow:
        flow = self.svc.confirm_measured_pixels_per_mm()
        return Flow.from_model(flow)

    @rpc.method
    def confirm_manual_pixels_per_mm(self) -> Flow:
        flow = self.svc.confirm_manual_pixels_per_mm()
        return Flow.from_model(flow)

    @rpc.method
    def skip(self) -> Flow:
        flow = self.svc.skip()
        return Flow.from_model(flow)


class Flow(Schema, frozen=True):
    state: m.State
    outcome: m.StepOutcome

    initial_position: Vec3
    initial_pixels_per_mm: float

    position: Vec3
    pixels_per_mm: float

    options: measurement.NozzleOptions
    position_result: measurement.rpc.XYResult | None
    pixels_per_mm_result: measurement.rpc.ScalarResult | None

    @classmethod
    def from_model(cls, flow: m.Flow):
        return cls(
            state=flow.state,
            initial_position=flow.initial_position,
            initial_pixels_per_mm=flow.initial_pixels_per_mm,
            position=flow.position,
            pixels_per_mm=flow.pixels_per_mm,
            options=flow.options,
            position_result=measurement.rpc.to_schema(flow.position_result),
            pixels_per_mm_result=measurement.rpc.to_schema(flow.pixels_per_mm_result),
            outcome=flow.outcome,
        )


Flow.model_rebuild()
