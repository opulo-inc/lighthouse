# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, override

from glimmer.common.geometry import Vec2, Vec3
from glimmer.common.geometry.vec2 import Vec2Like
from glimmer.common.result import Err, Ok
from glimmer.dogfood.app.common.jogger import IRobotXYZ, XYZRobotStub

from .values import (
    MeasureError,
    MeasureNozzleOptions,
    ScalarMeasurement,
    ScalarMeasureResult,
    XYMeasurement,
    XYMeasureResult,
)


class IMachineService(Protocol):
    def get_bottom_camera_position(self) -> Vec3: ...
    def set_bottom_camera_position(self, position: Vec3) -> None: ...
    def get_bottom_camera_pixels_per_mm(self) -> float: ...
    def set_bottom_camera_pixels_per_mm(self, pixels_per_mm: float) -> None: ...

    def measure_bottom_camera_position(
        self, starting_position: Vec2, options: MeasureNozzleOptions
    ) -> XYMeasureResult: ...
    def measure_bottom_camera_pixels_per_mm(
        self, starting_position: Vec2, options: MeasureNozzleOptions
    ) -> ScalarMeasureResult: ...

    def create_bottom_camera_robot(self) -> IRobotXYZ:
        """This robot should work in nozzle coordinates"""
        ...


@dataclass(kw_only=True, slots=True)
class MachineServiceStub(IMachineService):
    position_: Vec3 = Vec3()
    pixels_per_mm_: float = 1

    robot_: XYZRobotStub = field(init=False, default_factory=XYZRobotStub)
    measure_position_result_: XYMeasureResult | None = None
    measure_position_: Vec2 | None = None
    measure_options_: MeasureNozzleOptions | None = None
    measure_pixels_per_mm_result_: ScalarMeasureResult | None = None
    measure_pixels_per_mm_position_: Vec2 | None = None

    def set_measure_position_result_ok_(self, value: Vec2Like):
        self.measure_position_result_ = Ok(XYMeasurement(Vec2(value)))

    def set_measure_position_result_err_(self, message: str):
        self.measure_position_result_ = Err(MeasureError(message=message))

    def set_measure_pixels_per_mm_result_ok_(self, value: float):
        self.measure_pixels_per_mm_result_ = Ok(ScalarMeasurement(value))

    def set_measure_pixels_per_mm_result_err_(self, message: str):
        self.measure_pixels_per_mm_result_ = Err(MeasureError(message=message))

    @override
    def get_bottom_camera_position(self):
        return self.position_

    @override
    def set_bottom_camera_position(self, position):
        self.position_ = position

    @override
    def get_bottom_camera_pixels_per_mm(self):
        return self.pixels_per_mm_

    @override
    def set_bottom_camera_pixels_per_mm(self, pixels_per_mm):
        self.pixels_per_mm_ = pixels_per_mm

    @override
    def measure_bottom_camera_position(self, starting_position, options):
        assert self.measure_position_result_ is not None
        self.measure_options_ = options
        self.measure_position_ = starting_position

        match self.measure_position_result_:
            case Ok(result):
                self.robot_.position_ = Vec3(result.value, self.robot_.position_.z)
            case _:
                pass

        return self.measure_position_result_

    @override
    def measure_bottom_camera_pixels_per_mm(self, starting_position, options):
        assert self.measure_pixels_per_mm_result_ is not None
        self.measure_options_ = options
        self.measure_pixels_per_mm_position_ = starting_position
        return self.measure_pixels_per_mm_result_

    @override
    def create_bottom_camera_robot(self):
        return self.robot_
