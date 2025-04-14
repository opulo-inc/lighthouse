# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from dataclasses import dataclass
from typing import override

import pytest

from glimmer.common.geometry import Vec2D, Vec3D
from glimmer.simulator.lumen_simulator import LumenSimulatorState
from glimmer.vision import VisionImage

from ._test_helpers import BaseSimulatedNozzleRobot
from .nozzle_mark_offset_calibration import NozzleMarkOffsetCalibrator


@dataclass(kw_only=True, slots=True)
class SimulatedRobot(BaseSimulatedNozzleRobot, NozzleMarkOffsetCalibrator.IRobot):
    def set_mark_(self):
        x, y = self.state_.left_position()
        self.state_.nozzle_mark_circle = (x, y, 0.5)

    @override
    def default_nozzle_mark_position(self) -> Vec3D:
        return Vec3D(100, 100, 10)

    @override
    def capture_image(self) -> VisionImage:
        return self.visualizer_.capture_top_image(self.state_)


@pytest.mark.slow
def test_against_simulation():
    # Tests against the simulator using the easiest case - the nozzle offset is already accurate.
    state = LumenSimulatorState()
    robot = SimulatedRobot(
        state_=state,
        nozzle_offset_=Vec2D.create(state.left_offset),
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
    assert robot.nozzle_offset_ == cal.measured_nozzle_offset


@pytest.mark.slow
def test_against_simulation_with_offset():
    # Tests against the simulator with there being some error in the starting offset.
    state = LumenSimulatorState()
    offset_error = Vec2D(1, -1)
    assumed_offset = Vec2D.create(state.left_offset) + offset_error
    robot = SimulatedRobot(
        state_=state,
        nozzle_offset_=assumed_offset,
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
    assert robot.nozzle_offset_ == cal.measured_nozzle_offset
