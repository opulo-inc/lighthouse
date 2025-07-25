# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from dataclasses import dataclass, field
from typing import override

import pytest

from glimmer import simulator
from glimmer.common.geometry import Vec2

from .nozzle_offset_calibration import NozzleOffsetCalibrator


@dataclass(kw_only=True, slots=True)
class SimulatedRobot(simulator.SimulatedNozzleRobot, NozzleOffsetCalibrator.IRobot):
    initial_nozzle_offset_: Vec2 = field(default_factory=Vec2.zero)
    saved_nozzle_offset_: Vec2 | None = field(init=False, default=None)

    @override
    def camera_position(self) -> Vec2:
        return self.bottom_camera_position()

    @override
    def initial_nozzle_offset(self) -> Vec2:
        return self.initial_nozzle_offset_

    @override
    def move(self, x: float, y: float) -> None:
        self.lumen_.move_safe_z()
        self.lumen_.move_xy((x, y))

    @override
    def save_nozzle_offset(self, offset: Vec2) -> None:
        self.saved_nozzle_offset_ = offset


@pytest.mark.slow
def test_against_simulation(save_debug_images):
    # Tests against the simulator using the easiest case - the nozzle offset is already accurate.
    robot = SimulatedRobot.create_left()
    robot.initial_nozzle_offset_ = Vec2(robot.simulator_.lumen.left_nozzle.offset)

    cal = NozzleOffsetCalibrator(robot=robot)

    # Step 1 - seek camera center
    cal.step_2_seek_nozzle_to_camera_center()
    assert robot.nozzle_.xy().is_close(robot.lumen_.bottom_camera.xy(), 1e-3)
    assert cal.measured_nozzle_offset is not None
    assert cal.measured_nozzle_offset.is_close(robot.nozzle_.offset, 1e-3)

    # Step 2 - save results
    cal.step_3_apply_results()
    assert robot.saved_nozzle_offset_ == cal.measured_nozzle_offset


@pytest.mark.slow
def test_against_simulation_with_offset(save_debug_images):
    # Tests against the simulator with there being some error in the starting offset.
    robot = SimulatedRobot.create_left()
    robot.initial_nozzle_offset_ = Vec2(robot.simulator_.lumen.left_nozzle.offset) + Vec2(1, -1)

    cal = NozzleOffsetCalibrator(robot=robot)

    # Step 1 - seek camera center
    cal.step_2_seek_nozzle_to_camera_center()

    assert robot.nozzle_.xy().is_close(robot.lumen_.bottom_camera.xy(), 1e-3)
    assert cal.measured_nozzle_offset is not None
    assert cal.measured_nozzle_offset.is_close(robot.nozzle_.offset, 1e-3)

    # Step 2 - save results
    cal.step_3_apply_results()
    assert robot.saved_nozzle_offset_ == cal.measured_nozzle_offset
