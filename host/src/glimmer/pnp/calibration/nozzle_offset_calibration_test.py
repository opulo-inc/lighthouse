# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from dataclasses import dataclass
from typing import override

import pytest

from glimmer.common.geometry import Vec2

from .nozzle_offset_calibration import NozzleOffsetCalibrator
from .simulated_robots import SimulatedNozzleRobot


@dataclass(kw_only=True, slots=True)
class SimulatedRobot(SimulatedNozzleRobot, NozzleOffsetCalibrator.IRobot):
    @override
    def camera_position(self) -> Vec2:
        return self.bottom_camera_position()


@pytest.mark.slow
def test_against_simulation(save_debug_images):
    # Tests against the simulator using the easiest case - the nozzle offset is already accurate.
    robot = SimulatedRobot.create_left()

    cal = NozzleOffsetCalibrator(
        robot=robot,
        save_vision_timelines=save_debug_images,
    )

    # Step 1 - seek camera center
    cal.step_2_seek_nozzle_to_camera_center()
    assert robot.nozzle_.xy().is_close(robot.lumen_.bottom_camera.xy(), 1e-3)
    assert cal.measured_nozzle_offset is not None
    assert cal.measured_nozzle_offset.is_close(robot.nozzle_.offset, 1e-3)

    # Step 2 - save results
    cal.step_3_apply_results()
    assert robot.nozzle_offset_ == cal.measured_nozzle_offset


@pytest.mark.slow
def test_against_simulation_with_offset(save_debug_images):
    # Tests against the simulator with there being some error in the starting offset.
    robot = SimulatedRobot.create_left()
    robot.nozzle_offset_ = Vec2(robot.nozzle_.offset) + Vec2(1, -1)

    cal = NozzleOffsetCalibrator(
        robot=robot,
        save_vision_timelines=save_debug_images,
    )

    # Step 1 - seek camera center
    cal.step_2_seek_nozzle_to_camera_center()

    assert robot.nozzle_.xy().is_close(robot.lumen_.bottom_camera.xy(), 1e-3)
    assert cal.measured_nozzle_offset is not None
    assert cal.measured_nozzle_offset.is_close(robot.nozzle_.offset, 1e-3)

    # Step 2 - save results
    cal.step_3_apply_results()
    assert robot.nozzle_offset_ == cal.measured_nozzle_offset
