# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from pathlib import Path

import pytest

from glimmer.common.geometry import Vec3
from glimmer.common.result import is_err, is_ok
from glimmer.dogfood.framework import ApplicationScenario

from .activity import CheckSecondaryNozzleActivity
from .machine_service import MachineServiceStub
from .service import CheckSecondaryNozzleService


@pytest.fixture
def machine() -> MachineServiceStub:
    return MachineServiceStub()


def test_basic_workflow(
    machine: MachineServiceStub,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    machine.reference_position_ = Vec3(10, 20, 5)
    machine.offset_ = Vec3(1, -1, 0)
    machine.set_measure_result_ok_((9, 21))

    service = CheckSecondaryNozzleService(machine=machine)
    activity = scenario.launch(CheckSecondaryNozzleActivity(service=service), enable_recorder=True)

    state = activity.state()
    assert state.state == "prepared", "should be prepared"
    assert state.name == "secondary"
    assert state.reference_position == (10, 20, 5)
    assert state.initial_offset == (1, -1, 0)
    assert state.offset == (1, -1, 0)

    activity.actions.measure()

    state = activity.state()
    assert state.state == "measured", "should have successfully measured"
    assert state.position == (9, 21, 5), "should have moved over the the measure position"
    assert state.offset == (1, -1, 0), "should still be the same offset"
    assert is_ok(state.result), "should be ok"

    activity.actions.confirm_measured()

    state = activity.state()
    assert state.state == "done", "should be done"
    assert state.was_manual is False, "should not be manual"

    assert activity.is_current is False, "should have popped itself off the stack"

    assert machine.set_offset_ == (1, -1, 0), "should have set the offset back to the machine"

    # Save example data
    for state in activity.recorder().unique_timeline_of(lambda s: s.state):
        scenario.encode_and_save(state, example_data_path / f"{state.state}.json")


def test_measure_fail_and_manual(
    machine: MachineServiceStub,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    machine.reference_position_ = Vec3(10, 20, 5)
    machine.offset_ = Vec3(1, -1, 0)

    service = CheckSecondaryNozzleService(machine=machine)
    activity = scenario.launch(CheckSecondaryNozzleActivity(service=service))

    machine.set_measure_result_err_("oh no")

    activity.actions.measure()

    state = activity.state()
    assert state.state == "failed", "should be set to failed"
    assert is_err(state.result), "should be an error"
    assert state.position == (9, 21, 5), "should still be over the the measure position"
    scenario.encode_and_save(state, example_data_path / f"{state.state}.json")

    activity.actions.adjust_position(position=(10, 20))
    activity.actions.confirm_manual()

    state = activity.state()
    assert state.state == "done", "should be done"
    assert state.position == (10, 20, 5), "should be set to the manual position"
    assert state.offset == (0, 0, 0), "should have recalculated the offset"
    assert state.was_manual is True, "should be marked manual"

    assert activity.is_current is False, "should have popped itself off the stack"

    assert machine.set_offset_ == (0, 0, 0), "should have set the offset back to the machine"
