# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from pathlib import Path

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Vec3
from glimmer.dogfood.framework import ApplicationScenario

from .activity import CheckPrimaryNozzleActivity
from .machine_service import IMachineService, create_machine_service_stub
from .service import CheckPrimaryNozzleService


@pytest.fixture
def machine() -> IMachineService:
    machine = create_machine_service_stub()
    pstub.method(machine.get_primary_nozzle_reference_position).return_value = Vec3(10, 20, 5)
    pstub.method(machine.get_primary_nozzle_offset).return_value = Vec3(1, -1, 0)
    return machine


def test_basic_workflow(
    machine: IMachineService,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    service = CheckPrimaryNozzleService(machine=machine)
    activity = scenario.launch(CheckPrimaryNozzleActivity(service=service), enable_recorder=True)

    state = activity.state()
    assert state.state == "prepared", "should be prepared"
    assert state.name == "primary"
    assert state.reference_position == (10, 20, 5)
    assert state.initial_offset == (1, -1, 0)
    assert state.offset == (1, -1, 0)

    activity.actions.move_to_reference()

    state = activity.state()
    assert state.state == "pending", "should be pending"
    assert state.offset == (1, -1, 0), "offset should still be the same"
    assert state.position == state.initial_position, "should be at the initial position"

    new_position = state.position + Vec3(3, 2, 1)
    activity.actions.adjust_position(new_position)

    state = activity.state()
    assert state.state == "pending", "should still be pending"
    assert state.offset == (-2, -3, -1), "should have changed the calculated offset"

    activity.actions.confirm()

    state = activity.state()
    assert state.state == "done", "should be done"

    assert activity.is_current is False, "should have popped itself off the stack"

    assert pstub.method(machine.confirm_primary_nozzle_offset).last_call == pstub.call((-2, -3, -1)), (
        "should have set the new offset on the machine"
    )

    # Save example data
    for state in activity.recorder().unique_timeline_of(lambda s: s.state):
        scenario.encode_and_save(state, example_data_path / f"{state.state}.json")


def test_cancel(
    machine: IMachineService,
    scenario: ApplicationScenario,
):
    service = CheckPrimaryNozzleService(machine=machine)
    activity = scenario.launch(CheckPrimaryNozzleActivity(service=service), enable_recorder=True)

    activity.actions.cancel()

    assert activity.state().was_cancelled is True
    assert scenario.state.current_activity is None
