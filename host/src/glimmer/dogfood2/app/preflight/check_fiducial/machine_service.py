# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Vec2

from .values import MeasureFiducialOptions, XYMeasureResult


class IMachineService(Protocol):
    def measure_fiducial_position(
        self, starting_position: Vec2, options: MeasureFiducialOptions
    ) -> XYMeasureResult: ...
    def move_head(self, position: Vec2): ...


def create_machine_service_stub() -> IMachineService:
    stub = pstub.create(IMachineService)
    pstub.method(stub.move_head).return_value = None
    return stub
