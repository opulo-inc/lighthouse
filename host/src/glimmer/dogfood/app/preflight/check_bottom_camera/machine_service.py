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
from glimmer.dogfood.app.preflight.common.measurement import (
    MeasureError,
    ScalarMeasurement,
    ScalarMeasureResult,
    XYMeasurement,
    XYMeasureResult,
)

from .values import MeasureOptions


class IMachineService(Protocol):
    def get_bottom_camera_position(self) -> Vec3: ...
    def set_bottom_camera_position(self, xyz: Vec3) -> None: ...
    def get_bottom_camera_pixels_per_mm(self) -> float: ...
    def set_bottom_camera_pixels_per_mm(self, pixels_per_mm: float) -> None: ...

    def measure_bottom_camera_position(self, xy: Vec2, options: MeasureOptions) -> XYMeasureResult: ...
    def measure_bottom_camera_pixels_per_mm(self, xy: Vec2, options: MeasureOptions) -> ScalarMeasureResult: ...

    def create_bottom_camera_robot(self) -> IRobotXYZ:
        """This robot should work in nozzle coordinates"""
        ...


@dataclass(kw_only=True, slots=True)
class MachineServiceStub(IMachineService):
    position_: Vec3 = Vec3()
    pixels_per_mm_: float = 1

    robot_: XYZRobotStub = field(init=False, default_factory=XYZRobotStub)
    measure_position_result_: XYMeasureResult | None = None
    measure_position_xy_: Vec2 | None = None
    measure_options_: MeasureOptions | None = None
    measure_pixels_per_mm_result_: ScalarMeasureResult | None = None
    measure_pixels_per_mm_xy_: Vec2 | None = None

    def set_measure_position_result_ok_(self, xy: Vec2Like):
        self.measure_position_result_ = Ok(XYMeasurement(Vec2(xy)))

    def set_measure_position_result_err_(self, message: str):
        self.measure_position_result_ = Err(MeasureError(message=message))

    def set_measure_pixels_per_mm_result_ok_(self, pixels_per_mm: float):
        self.measure_pixels_per_mm_result_ = Ok(ScalarMeasurement(pixels_per_mm))

    def set_measure_pixels_per_mm_result_err_(self, message: str):
        self.measure_pixels_per_mm_result_ = Err(MeasureError(message=message))

    @override
    def get_bottom_camera_position(self):
        return self.position_

    @override
    def set_bottom_camera_position(self, xyz):
        self.position_ = xyz

    @override
    def get_bottom_camera_pixels_per_mm(self):
        return self.pixels_per_mm_

    @override
    def set_bottom_camera_pixels_per_mm(self, pixels_per_mm):
        self.pixels_per_mm_ = pixels_per_mm

    @override
    def measure_bottom_camera_position(self, xy, options):
        assert self.measure_position_result_ is not None
        self.measure_options_ = options
        self.measure_position_xy_ = xy

        match self.measure_position_result_:
            case Ok(result):
                self.robot_.position_ = Vec3(result.value, self.robot_.position_.z)
            case _:
                pass

        return self.measure_position_result_

    @override
    def measure_bottom_camera_pixels_per_mm(self, xy, options):
        assert self.measure_pixels_per_mm_result_ is not None
        self.measure_options_ = options
        self.measure_pixels_per_mm_xy_ = xy
        return self.measure_pixels_per_mm_result_

    @override
    def create_bottom_camera_robot(self):
        return self.robot_
