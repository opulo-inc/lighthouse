# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, override

from glimmer.common.geometry import Vec2, Vec2Like, Vec3
from glimmer.common.result import Err, Ok
from glimmer.dogfood.app.common.jogger import IRobotXYZ, XYZRobotStub

from .values import MeasureError, MeasureNozzleOptions, XYMeasurement, XYMeasureResult


class IMachineService(Protocol):
    def get_secondary_nozzle_name(self) -> str: ...
    def get_secondary_nozzle_reference_position(self) -> Vec3: ...
    def get_secondary_nozzle_offset(self) -> Vec2: ...
    def set_secondary_nozzle_offset(self, offset: Vec2): ...
    def clear_secondary_nozzle_rotation(self): ...
    def measure_secondary_nozzle(self, starting_position: Vec2, options: MeasureNozzleOptions) -> XYMeasureResult: ...
    def create_secondary_nozzle_robot(self) -> IRobotXYZ:
        """NOTE: This robot must work on head coordinates, not nozzle coordinates"""
        ...


@dataclass(kw_only=True, slots=True)
class MachineServiceStub(IMachineService):
    name_: str = "secondary"
    reference_position_: Vec3 = field(default_factory=Vec3)
    offset_: Vec2 = field(default_factory=Vec2)
    set_offset_: Vec2 | None = None
    did_clear_rotation_: bool = False
    robot_: XYZRobotStub = field(init=False, default_factory=XYZRobotStub)
    measure_result_: XYMeasureResult | None = None
    measure_position_: Vec2 | None = None
    measure_options_: MeasureNozzleOptions | None = None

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
    def get_secondary_nozzle_offset(self) -> Vec2:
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
    def create_secondary_nozzle_robot(self):
        return self.robot_
