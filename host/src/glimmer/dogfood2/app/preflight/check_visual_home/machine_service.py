# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Vec2

from .values import MeasureFiducialOptions, XYMeasureResult


class IMachineService(Protocol):
    def is_visually_homed(self) -> bool: ...
    def get_visual_home_position(self) -> Vec2: ...
    def measure_visual_home_position(
        self, starting_position: Vec2, options: MeasureFiducialOptions
    ) -> XYMeasureResult: ...
    def confirm_visual_home_position(self, position: Vec2): ...
    def move_head_uncalibrated(self, position: Vec2): ...


def create_machine_service_stub() -> IMachineService:
    stub = pstub.create(IMachineService)
    pstub.method(stub.is_visually_homed).return_value = False
    pstub.method(stub.get_visual_home_position).return_value = Vec2()
    pstub.method(stub.confirm_visual_home_position).return_value = None
    pstub.method(stub.move_head_uncalibrated).return_value = None
    return stub
