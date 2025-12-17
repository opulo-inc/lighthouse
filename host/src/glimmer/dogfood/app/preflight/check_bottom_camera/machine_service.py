# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Vec2, Vec3

from .values import (
    MeasureNozzleOptions,
    ScalarMeasureResult,
    XYMeasureResult,
)


class IMachineService(Protocol):
    def get_bottom_camera_position(self) -> Vec3: ...
    def confirm_bottom_camera_position(self, position: Vec3) -> None: ...
    def get_bottom_camera_pixels_per_mm(self) -> float: ...
    def confirm_bottom_camera_pixels_per_mm(self, pixels_per_mm: float) -> None: ...

    def measure_bottom_camera_position(
        self, starting_position: Vec2, options: MeasureNozzleOptions
    ) -> XYMeasureResult: ...
    def measure_bottom_camera_pixels_per_mm(
        self, starting_position: Vec2, options: MeasureNozzleOptions
    ) -> ScalarMeasureResult: ...

    def move_bottom_camera_nozzle(self, position: Vec3):
        """Coordinates are in nozzle space"""


def create_machine_service_stub() -> IMachineService:
    stub = pstub.create(IMachineService)
    pstub.method(stub.get_bottom_camera_position).return_value = Vec3()
    pstub.method(stub.confirm_bottom_camera_position).return_value = None
    pstub.method(stub.get_bottom_camera_pixels_per_mm).return_value = 1
    pstub.method(stub.confirm_bottom_camera_pixels_per_mm).return_value = None
    pstub.method(stub.move_bottom_camera_nozzle).return_value = None
    return stub
