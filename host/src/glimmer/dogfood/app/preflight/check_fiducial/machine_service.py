# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, override

from glimmer.common.geometry import Vec2, Vec2Like
from glimmer.common.result import Err, Ok
from glimmer.dogfood.app.common.jogger import IRobotXY, XYRobotStub

from .values import MeasureError, MeasureFiducialOptions, XYMeasurement, XYMeasureResult


class IMachineService(Protocol):
    def measure_fiducial(self, starting_position: Vec2, options: MeasureFiducialOptions) -> XYMeasureResult: ...
    def create_fiducial_robot(self) -> IRobotXY: ...


@dataclass(kw_only=True, slots=True)
class MachineServiceStub(IMachineService):
    measure_position_: Vec2 | None = None
    measure_result_: XYMeasureResult | None = None
    measure_options_: MeasureFiducialOptions | None = None
    robot_: XYRobotStub = field(init=False, default_factory=XYRobotStub)

    def set_measure_result_ok_(self, position: Vec2Like):
        self.measure_result_ = Ok(XYMeasurement(Vec2(position)))

    def set_measure_result_err_(self, message: str):
        self.measure_result_ = Err(MeasureError(message=message))

    @override
    def measure_fiducial(self, starting_position, options):
        self.measure_position_ = starting_position
        self.measure_options_ = options
        assert self.measure_result_ is not None
        return self.measure_result_

    @override
    def create_fiducial_robot(self):
        return self.robot_
