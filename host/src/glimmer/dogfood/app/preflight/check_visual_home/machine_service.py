# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, override

from glimmer.common.geometry import Vec2, Vec2Like
from glimmer.dogfood.app.common.jogger import IRobotXY, XYRobotStub
from glimmer.dogfood.app.preflight.common.measurement import MeasureError, Measurement, MeasureResult
from glimmer.dogfood.framework import Err, Ok

from .model import MeasureOptions


class IMachineService(Protocol):
    def is_visually_homed(self) -> bool: ...
    def rough_visual_home_xy(self) -> Vec2: ...
    def measure_visual_home(self, xy: Vec2, options: MeasureOptions) -> MeasureResult: ...
    def confirm_visual_home(self, xy: Vec2): ...
    def create_visual_home_robot(self) -> IRobotXY: ...


@dataclass(kw_only=True, slots=True)
class MachineServiceStub(IMachineService):
    is_visually_homed_: bool = False
    rough_xy_: Vec2 = Vec2()
    measure_xy_: Vec2 | None = None
    options_: MeasureOptions | None = None
    measure_result_: MeasureResult | None = None
    confirmed_: Vec2 | None = None
    robot_: XYRobotStub = field(init=False, default_factory=XYRobotStub)

    def set_measure_result_ok_(self, position: Vec2Like):
        self.measure_result_ = Ok(Measurement(position=Vec2(position)))

    def set_measure_result_err_(self, message: str):
        self.measure_result_ = Err(MeasureError(message=message))

    @override
    def is_visually_homed(self):
        return self.is_visually_homed_

    @override
    def rough_visual_home_xy(self) -> Vec2:
        return self.rough_xy_

    @override
    def measure_visual_home(self, xy, options):
        self.measure_xy_ = xy
        self.options_ = options
        assert self.measure_result_ is not None
        return self.measure_result_

    @override
    def confirm_visual_home(self, xy):
        self.confirmed_ = xy

    @override
    def create_visual_home_robot(self):
        return self.robot_
