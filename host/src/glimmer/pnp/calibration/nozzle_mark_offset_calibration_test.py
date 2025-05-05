# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from dataclasses import dataclass
from typing import override

import pytest

from glimmer.common.geometry import Vec2, Vec3
from glimmer.vision import VisionImage

from .nozzle_mark_offset_calibration import NozzleMarkOffsetCalibrator
from .simulated_robots import SimulatedNozzleRobot


@dataclass(kw_only=True, slots=True)
class SimulatedRobot(SimulatedNozzleRobot, NozzleMarkOffsetCalibrator.IRobot):
    def set_mark_(self):
        x, y = self.nozzle_.xy()
        self.lumen_.nozzle_mark_circle = (x, y, 0.5)

    @override
    def default_nozzle_mark_position(self) -> Vec3:
        return Vec3(100, 100, 10)

    @override
    def capture_image(self) -> VisionImage:
        return self.capture_top_image()


@pytest.mark.slow
def test_against_simulation(save_debug_images):
    # Tests against the simulator using the easiest case - the nozzle offset is already accurate.
    robot = SimulatedRobot.create_left()
    robot.nozzle_offset_ = robot.nozzle_.offset

    cal = NozzleMarkOffsetCalibrator(
        robot=robot,
        save_vision_timelines=save_debug_images,
    )

    # Step 1 - move over mark position
    cal.step_1_move_nozzle_above_mark_position()
    assert robot.nozzle_.xyz() == Vec3(100, 100, robot.lumen_.safe_z)

    # Step 2 - make and measure mark
    robot.set_mark_()
    cal.step_2_make_and_measure_mark()

    assert cal.measured_nozzle_offset is not None
    assert cal.measured_nozzle_offset.is_close(robot.nozzle_.offset, 1e-3)

    # Step 3 - save results
    cal.step_3_apply_results()
    assert robot.nozzle_offset_ == cal.measured_nozzle_offset


@pytest.mark.slow
def test_against_simulation_with_offset(save_debug_images):
    # Tests against the simulator with there being some error in the starting offset.
    robot = SimulatedRobot.create_left()
    robot.nozzle_offset_ = Vec2(robot.nozzle_.offset) + Vec2(1, -1)

    cal = NozzleMarkOffsetCalibrator(
        robot=robot,
        save_vision_timelines=save_debug_images,
    )

    # Step 1 - move over mark position
    cal.step_1_move_nozzle_above_mark_position()
    assert robot.nozzle_.xyz() == Vec3(99, 101, robot.lumen_.safe_z)

    # Step 2 - make and measure mark
    robot.set_mark_()
    cal.step_2_make_and_measure_mark()

    assert cal.measured_nozzle_offset is not None
    assert cal.measured_nozzle_offset.is_close(robot.nozzle_.offset, 1e-3)

    # Step 3 - save results
    cal.step_3_apply_results()
    assert robot.nozzle_offset_ == cal.measured_nozzle_offset
