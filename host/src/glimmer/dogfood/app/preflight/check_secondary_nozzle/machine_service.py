# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, override

from glimmer.common.geometry import Vec2, Vec2Like, Vec3
from glimmer.common.result import Err, Ok

from .values import MeasureError, MeasureNozzleOptions, XYMeasurement, XYMeasureResult


class IMachineService(Protocol):
    def get_secondary_nozzle_name(self) -> str: ...
    def get_secondary_nozzle_reference_position(self) -> Vec3: ...
    def get_secondary_nozzle_offset(self) -> Vec3: ...
    def set_secondary_nozzle_offset(self, offset: Vec3): ...
    def clear_secondary_nozzle_rotation(self): ...
    def measure_secondary_nozzle(self, starting_position: Vec3, options: MeasureNozzleOptions) -> XYMeasureResult: ...
    def move_secondary_nozzle_uncalibrated(self, position: Vec3):
        """NOTE: XY should be head coordinates, not nozzle coordinates. Z should be the nozzle's Z."""


@dataclass(kw_only=True, slots=True)
class MachineServiceStub(IMachineService):
    name_: str = "secondary"
    reference_position_: Vec3 = Vec3()
    offset_: Vec3 = Vec3()
    set_offset_: Vec3 | None = None
    did_clear_rotation_: bool = False
    measure_result_: XYMeasureResult | None = None
    measure_position_: Vec3 | None = None
    measure_options_: MeasureNozzleOptions | None = None
    nozzle_position_: Vec3 = Vec3()

    def set_measure_result_ok_(self, position: Vec2Like):
        self.measure_result_ = Ok(XYMeasurement(Vec2(position)))

    def set_measure_result_err_(self, message: str):
        self.measure_result_ = Err(MeasureError(message=message))

    @override
    def get_secondary_nozzle_name(self):
        return self.name_

    @override
    def get_secondary_nozzle_reference_position(self):
        return self.reference_position_

    @override
    def get_secondary_nozzle_offset(self):
        return self.offset_

    @override
    def set_secondary_nozzle_offset(self, offset):
        self.set_offset_ = offset
        self.offset_ = offset

    @override
    def clear_secondary_nozzle_rotation(self):
        self.did_clear_rotation_ = True

    @override
    def measure_secondary_nozzle(self, starting_position, options):
        self.measure_position_ = starting_position
        self.measure_options_ = options
        assert self.measure_result_ is not None
        return self.measure_result_

    @override
    def move_secondary_nozzle_uncalibrated(self, position: Vec3):
        self.nozzle_position_ = position
