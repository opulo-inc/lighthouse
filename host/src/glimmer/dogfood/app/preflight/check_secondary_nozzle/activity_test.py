# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest

from glimmer.common.geometry import Vec2, Vec3
from glimmer.common.result import is_err, is_ok
from glimmer.dogfood.framework import ApplicationScenario

from .activity import CheckSecondaryNozzleActivity
from .machine_service import MachineServiceStub
from .service import CheckSecondaryNozzleService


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


def test_basic_workflow(
    machine: MachineServiceStub,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    machine.reference_position_ = Vec3(10, 20, 5)
    machine.offset_ = Vec2(1, -1)
    machine.set_measure_result_ok_((9, 21))

    service = CheckSecondaryNozzleService(machine=machine)
    activity = scenario.launch(CheckSecondaryNozzleActivity(service=service), enable_recorder=True)

    state = activity.state()
    assert state.check.state == "prepared", "should be prepared"
    assert state.check.name == "secondary"
    assert state.check.reference_position == (10, 20, 5)
    assert state.check.initial_offset == (1, -1)
    assert state.check.offset == (1, -1)
    activity.save_encoded_state("prepared.json")

    activity.actions.measure()

    state = activity.state()
    assert state.check.state == "measured", "should have successfully measured"
    assert state.check.position == (9, 21), "should have moved over the the measure position"
    assert state.check.offset == (1, -1), "should still be the same offset"
    assert is_ok(state.check.result), "should be ok"
    activity.save_encoded_state(dest="measured.json")

    activity.actions.confirm_measured()

    state = activity.state()
    assert state.check.state == "done", "should be done"
    assert state.check.was_manual is False, "should not be manual"
    activity.save_encoded_state(dest="done-measured.json")

    assert activity.is_current is False, "should have popped itself off the stack"

    assert machine.set_offset_ == (1, -1), "should have set the offset back to the machine"

    # Save example data
    for state in activity.recorder().unique_timeline_of(lambda s: s.check.state):
        scenario.encode_and_save(state, example_data_path / f"{state.check.state}.json")


def test_measure_fail_and_manual(
    machine: MachineServiceStub,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    machine.reference_position_ = Vec3(10, 20, 5)
    machine.offset_ = Vec2(1, -1)

    service = CheckSecondaryNozzleService(machine=machine)
    activity = scenario.launch(CheckSecondaryNozzleActivity(service=service))

    machine.set_measure_result_err_("oh no")

    activity.actions.measure()

    state = activity.state()
    assert state.check.state == "modified", "should be set to modified, since measure failed"
    assert is_err(state.check.result), "should be an error"
    assert state.check.position == (9, 21), "should still be over the the measure position"
    activity.save_encoded_state(example_data_path / "modified_errored.json")

    activity.actions.adjust_xy(xy=(10, 20))
    activity.actions.confirm_manual()

    state = activity.state()
    assert state.check.state == "done", "should be done"
    assert state.check.position == (10, 20), "should be set to the manual position"
    assert state.check.offset == (0, 0), "should have recalculated the offset"
    assert state.check.was_manual is True, "should be marked manual"

    assert activity.is_current is False, "should have popped itself off the stack"

    assert machine.set_offset_ == (0, 0), "should have set the offset back to the machine"
