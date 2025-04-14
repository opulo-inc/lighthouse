# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from dataclasses import dataclass, field
from typing import override

import pytest

from glimmer.common.geometry import Vec2D
from glimmer.simulator.lumen_simulator import LumenSimulatorState
from glimmer.simulator.visualizer import Visualizer
from glimmer.vision import VisionImage

from .nozzle_offset_calibration import NozzleOffsetCalibrator


@dataclass(kw_only=True, slots=True)
class SimulatedRobotStub(NozzleOffsetCalibrator.IRobot):
    state_: LumenSimulatorState = field(default_factory=LumenSimulatorState)
    visualizer_: Visualizer = field(default_factory=Visualizer)
    saved_nozzle_offset_: Vec2D | None = None
    assumed_offset_: Vec2D

    @override
    def is_homed(self) -> bool:
        return True

    @override
    def is_xy_calibrated(self) -> bool:
        return True

    @override
    def head_position(self) -> Vec2D:
        return self.state_.xy()

    @override
    def bottom_camera_position(self) -> Vec2D:
        return Vec2D.create(self.state_.bottom_camera_position)

    @override
    def move(self, x: float, y: float) -> None:
        xy = Vec2D(x, y) - self.assumed_offset_
        self.state_.x_axis = xy.x
        self.state_.y_axis = xy.y
        self.state_.z_axis = self.state_.safe_z()

    @override
    def move_nozzle_to_homing_fiducial(self) -> None:
        pass

    @override
    def capture_image(self) -> VisionImage:
        return self.visualizer_.capture_bottom_image(self.state_)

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

    cal = NozzleOffsetCalibrator(
        robot=robot,
        save_vision_timelines=True,
    )

    # Step 1 - seek camera center
    cal.step_1_seek_nozzle_to_camera_center()
    assert state.left_position().is_close(state.bottom_camera_position, 1e-3)
    assert cal.measured_nozzle_offset is not None
    assert cal.measured_nozzle_offset.is_close(state.left_offset, 1e-3)

    # Step 2 - save results
    cal.step_2_apply_results()
    assert robot.saved_nozzle_offset_ == cal.measured_nozzle_offset


@pytest.mark.slow
def test_against_simulation_with_offset():
    # Tests against the simulator with there being some error in the starting offset.
    state = LumenSimulatorState()
    offset_error = Vec2D(1, -1)
    assumed_offset = Vec2D.create(state.left_offset) + offset_error

    state = LumenSimulatorState()
    robot = SimulatedRobotStub(
        state_=state,
        assumed_offset_=assumed_offset,
    )

    cal = NozzleOffsetCalibrator(
        robot=robot,
        save_vision_timelines=True,
    )

    # Step 1 - seek camera center
    cal.step_1_seek_nozzle_to_camera_center()
    assert state.left_position().is_close(state.bottom_camera_position, 1e-3)
    assert cal.measured_nozzle_offset is not None
    assert cal.measured_nozzle_offset.is_close(state.left_offset, 1e-3)

    # Step 2 - save results
    cal.step_2_apply_results()
    assert robot.saved_nozzle_offset_ == cal.measured_nozzle_offset
