# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from pathlib import Path

import pytest

from glimmer.common.geometry import Vec3
from glimmer.dogfood.framework import ApplicationScenario

from .activity import CheckBottomCameraActivity
from .machine_service import MachineServiceStub
from .service import CheckBottomCameraService


@pytest.fixture
def machine() -> MachineServiceStub:
    return MachineServiceStub()


def test_basic_workflow(machine: MachineServiceStub, scenario: ApplicationScenario, example_data_path: Path):
    machine.position_ = Vec3(10, 20, 5)
    machine.pixels_per_mm_ = 42

    service = CheckBottomCameraService(machine=machine)
    activity = scenario.launch(CheckBottomCameraActivity(service=service), enable_recorder=True)

    state = activity.state()
    assert state.check.state == "prepared", "should have prepared"
    assert state.check.position == (10, 20, 5), "should be set to the initial position"
    assert state.check.pixels_per_mm == 42, "should be set to the initial pixels/mm"

    machine.set_measure_position_result_ok_((11, 19))
    activity.actions.measure_position()

    state = activity.state()
    assert state.check.state == "position_measured", "should have successfully measured the position"
    assert state.check.position == (11, 19, 5), "should have updated position based on the result"
    assert state.jogger.position == (11, 19, 5), "should have updated the jogger position as well"

    machine.set_measure_pixels_per_mm_result_ok_(41)

    activity.actions.confirm_measured_position()

    assert machine.position_ == (11, 19, 5), "should have saved the position to the machine"

    state = activity.state()
    assert state.check.state == "pixels_per_mm_measured", "should have successfully measured pixels/mm"
    assert state.check.pixels_per_mm == 41, "should have set pixels/mm from result"
    assert state.check.position == (11, 19, 5), "should not have modified position"

    activity.actions.confirm_measured_pixels_per_mm()

    assert machine.pixels_per_mm_ == 41, "should have saved the pixels/mm to the machine"

    state = activity.state()
    assert state.check.state == "done", "should be done"

    # Save example data
    for state in activity.recorder().unique_timeline_of(lambda s: s.check.state):
        scenario.encode_and_save(state, example_data_path / f"{state.check.state}.json")


def test_manual_workflow(machine: MachineServiceStub, scenario: ApplicationScenario, example_data_path: Path):
    machine.position_ = Vec3(10, 20, 5)
    machine.pixels_per_mm_ = 42
    machine.set_measure_position_result_err_("naur")
    machine.set_measure_pixels_per_mm_result_err_("nope")

    service = CheckBottomCameraService(machine=machine)
    activity = scenario.launch(CheckBottomCameraActivity(service=service), enable_recorder=True)

    state = activity.state()
    assert state.check.state == "prepared", "should have prepared"

    activity.actions.measure_position()

    state = activity.state()
    assert state.check.state == "position_failed", "should be failed"
    assert state.check.position == machine.position_, "should be at the initial position"
    scenario.encode_and_save(state, example_data_path / f"{state.check.state}.json")

    manual_position = machine.position_ + Vec3(1, 2, 0)
    activity.actions.adjust_position(manual_position)

    state = activity.state()
    assert state.check.state == "position_modified", "should be modified since the position was changed"
    assert state.check.position == manual_position, "should be at the new position"
    assert machine.position_ != manual_position, "should not have updated the machine position yet"
    scenario.encode_and_save(state, example_data_path / f"{state.check.state}.json")

    activity.actions.confirm_manual_position()

    assert machine.position_ == manual_position, "should have updated the machine position"

    state = activity.state()
    assert state.check.state == "pixels_per_mm_failed", "should have tried to measure pixels/mm and failed"
    assert state.check.pixels_per_mm == machine.pixels_per_mm_, "should still be the initial pixels/mm"
    scenario.encode_and_save(state, example_data_path / f"{state.check.state}.json")

    activity.actions.confirm_manual_pixels_per_mm()

    state = activity.state()
    assert state.check.state == "done", "should be done"
