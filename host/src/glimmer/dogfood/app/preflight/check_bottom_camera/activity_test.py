# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from collections.abc import Generator

import pytest

from glimmer.common.geometry import Vec3
from glimmer.dogfood.framework import ApplicationScenario

from .activity import CheckBottomCameraActivity
from .machine_service import MachineServiceStub
from .service import CheckBottomCameraService


@pytest.fixture
def machine() -> MachineServiceStub:
    return MachineServiceStub()


@pytest.fixture
def scenario() -> Generator[ApplicationScenario]:
    scenario = ApplicationScenario()

    try:
        yield scenario
    finally:
        scenario.shutdown()


def test_basic_workflow(machine: MachineServiceStub, scenario: ApplicationScenario):
    machine.position_ = Vec3(10, 20, 5)
    machine.pixels_per_mm_ = 42

    service = CheckBottomCameraService(machine=machine)
    activity = scenario.launch(CheckBottomCameraActivity(service=service))

    state = activity.state()
    assert state.check.state == "prepared", "should have prepared"
    assert state.check.position == (10, 20, 5), "should be set to the initial position"
    assert state.check.pixels_per_mm == 42, "should be set to the initial pixels/mm"
    activity.save_encoded_state("prepared.json")

    machine.set_measure_position_result_ok_((11, 19))
    activity.actions.measure_position()

    state = activity.state()
    assert state.check.state == "position_measured", "should have successfully measured the position"
    assert state.check.position == (11, 19, 5), "should have updated position based on the result"
    assert state.jogger.position == (11, 19, 5), "should have updated the jogger position as well"
    activity.save_encoded_state("position-measured.json")

    machine.set_measure_pixels_per_mm_result_ok_(41)

    activity.actions.confirm_position()

    assert machine.position_ == (11, 19, 5), "should have saved the position to the machine"

    state = activity.state()
    assert state.check.state == "pixels_per_mm_measured", "should have successfully measured pixels/mm"
    assert state.check.pixels_per_mm == 41, "should have set pixels/mm from result"
    assert state.check.position == (11, 19, 5), "should not have modified position"
    activity.save_encoded_state("pixels-per-mm-measured.json")

    activity.actions.confirm_pixels_per_mm()

    assert machine.pixels_per_mm_ == 41, "should have saved the pixels/mm to the machine"

    state = activity.state()
    assert state.check.state == "done", "should be done"
    activity.save_encoded_state("done.json")
