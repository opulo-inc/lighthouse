# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from dataclasses import dataclass
from typing import override

import pytest

from glimmer.common.geometry import Vec2D
from glimmer.simulator.lumen_simulator import LumenSimulatorState
from glimmer.vision import VisionImage

from ._test_helpers import BaseSimulatedNozzleRobot
from .nozzle_offset_calibration import NozzleOffsetCalibrator


@dataclass(kw_only=True, slots=True)
class SimulatedRobot(BaseSimulatedNozzleRobot, NozzleOffsetCalibrator.IRobot):
    @override
    def camera_position(self) -> Vec2D:
        return Vec2D.create(self.state_.bottom_camera_position)

    @override
    def capture_image(self) -> VisionImage:
        return self.visualizer_.capture_bottom_image(self.state_)


@pytest.mark.slow
def test_against_simulation():
    # Tests against the simulator using the easiest case - the nozzle offset is already accurate.
    state = LumenSimulatorState()
    robot = SimulatedRobot(
        state_=state,
        nozzle_offset_=Vec2D.create(state.left_offset),
    )

    cal = NozzleOffsetCalibrator(
        robot=robot,
        save_vision_timelines=False,
    )

    # Step 1 - seek camera center
    cal.step_1_seek_nozzle_to_camera_center()
    assert state.left_position().is_close(state.bottom_camera_position, 1e-3)
    assert cal.measured_nozzle_offset is not None
    assert cal.measured_nozzle_offset.is_close(state.left_offset, 1e-3)

    # Step 2 - save results
    cal.step_2_apply_results()
    assert robot.nozzle_offset_ == cal.measured_nozzle_offset


@pytest.mark.slow
def test_against_simulation_with_offset():
    # Tests against the simulator with there being some error in the starting offset.
    state = LumenSimulatorState()
    offset_error = Vec2D(1, -1)
    assumed_offset = Vec2D.create(state.left_offset) + offset_error

    state = LumenSimulatorState()
    robot = SimulatedRobot(
        state_=state,
        nozzle_offset_=assumed_offset,
    )

    cal = NozzleOffsetCalibrator(
        robot=robot,
        save_vision_timelines=False,
    )

    # Step 1 - seek camera center
    cal.step_1_seek_nozzle_to_camera_center()
    assert state.left_position().is_close(state.bottom_camera_position, 1e-3)
    assert cal.measured_nozzle_offset is not None
    assert cal.measured_nozzle_offset.is_close(state.left_offset, 1e-3)

    # Step 2 - save results
    cal.step_2_apply_results()
    assert robot.nozzle_offset_ == cal.measured_nozzle_offset
