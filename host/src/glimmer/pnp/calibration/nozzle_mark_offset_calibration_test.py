# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from dataclasses import dataclass, field
from typing import override

import pytest

from glimmer.common.geometry import Vec2D, Vec3D
from glimmer.simulator.lumen_simulator import LumenSimulatorState
from glimmer.simulator.visualizer import Visualizer
from glimmer.vision import VisionImage

from .nozzle_mark_offset_calibration import NozzleMarkOffsetCalibrator


@dataclass(kw_only=True, slots=True)
class SimulatedRobotStub(NozzleMarkOffsetCalibrator.IRobot):
    state_: LumenSimulatorState = field(default_factory=LumenSimulatorState)
    visualizer_: Visualizer = field(default_factory=Visualizer)
    saved_nozzle_offset_: Vec2D | None = None
    assumed_offset_: Vec2D

    def set_mark_(self):
        x, y = self.state_.left_position()
        self.state_.nozzle_mark_circle = (x, y, 0.5)

    @override
    def is_homed(self) -> bool:
        return True

    @override
    def is_xy_calibrated(self) -> bool:
        return True

    @override
    def default_nozzle_mark_position(self) -> Vec3D:
        return Vec3D(100, 100, 10)

    @override
    def nozzle_offset(self) -> Vec2D:
        return self.assumed_offset_

    @override
    def move_camera(self, x: float, y: float) -> None:
        self.state_.x_axis = x
        self.state_.y_axis = y
        self.state_.z_axis = self.state_.safe_z()

    @override
    def move(self, x: float, y: float) -> None:
        xy = Vec2D(x, y) - self.assumed_offset_
        self.state_.x_axis = xy.x
        self.state_.y_axis = xy.y
        self.state_.z_axis = self.state_.safe_z()

    @override
    def move_z(self, z: float) -> None:
        self.state_.z_axis = z

    @override
    def move_safe_z(self) -> None:
        self.state_.z_axis = self.state_.safe_z()

    @override
    def move_nozzle_to_homing_fiducial(self) -> None:
        self.state_.x_axis = 42
        self.state_.y_axis = 42
        self.state_.z_axis = self.state_.safe_z()

    @override
    def capture_image(self) -> VisionImage:
        return self.visualizer_.capture_top_image(self.state_)

    @override
    def save_nozzle_offset(self, offset: Vec2D) -> None:
        self.saved_nozzle_offset_ = offset
        self.assumed_offset_ = offset


@pytest.mark.slow
def test_against_simulation():
    # Tests against the simulator using the easiest case - the nozzle offset is already accurate.
    state = LumenSimulatorState()
    robot = SimulatedRobotStub(
        state_=state,
        assumed_offset_=Vec2D.create(state.left_offset),
    )

    cal = NozzleMarkOffsetCalibrator(
        robot=robot,
        save_vision_timelines=False,
    )

    # Step 1 - move over mark position
    cal.step_1_move_nozzle_above_mark_position()
    assert state.left_position() == Vec2D(100, 100)
    assert state.z_axis == state.safe_z()

    # Step 2 - make and measure mark
    robot.set_mark_()
    cal.step_2_make_and_measure_mark()

    assert cal.measured_nozzle_offset is not None
    assert cal.measured_nozzle_offset.is_close(state.left_offset, 1e-3)

    # Step 3 - save results
    cal.step_3_apply_results()
    assert robot.saved_nozzle_offset_ == cal.measured_nozzle_offset


@pytest.mark.slow
def test_against_simulation_with_offset():
    # Tests against the simulator with there being some error in the starting offset.
    state = LumenSimulatorState()
    offset_error = Vec2D(1, -1)
    assumed_offset = Vec2D.create(state.left_offset) + offset_error
    robot = SimulatedRobotStub(
        state_=state,
        assumed_offset_=assumed_offset,
    )

    cal = NozzleMarkOffsetCalibrator(
        robot=robot,
        save_vision_timelines=False,
    )

    # Step 1 - move over mark position
    cal.step_1_move_nozzle_above_mark_position()
    assert state.left_position() == Vec2D(99, 101)
    assert state.z_axis == state.safe_z()

    # Step 2 - make and measure mark
    robot.set_mark_()
    cal.step_2_make_and_measure_mark()

    assert cal.measured_nozzle_offset is not None
    assert cal.measured_nozzle_offset.is_close(state.left_offset, 1e-3)

    # Step 3 - save results
    cal.step_3_apply_results()
    assert robot.saved_nozzle_offset_ == cal.measured_nozzle_offset
