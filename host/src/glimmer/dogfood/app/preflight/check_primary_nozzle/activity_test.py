# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest

from glimmer.common.geometry import Vec3
from glimmer.dogfood.framework import ApplicationScenario

from .activity import CheckPrimaryNozzleActivity
from .machine_service import MachineServiceStub
from .service import CheckPrimaryNozzleService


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
    machine.offset_ = Vec3(1, -1, 0)

    service = CheckPrimaryNozzleService(machine=machine)
    activity = scenario.launch(CheckPrimaryNozzleActivity(service=service), enable_recorder=True)

    state = activity.state()
    assert state.check.state == "prepared", "should be prepared"
    assert state.check.name == "primary"
    assert state.check.reference_position == (10, 20, 5)
    assert state.check.initial_offset == (1, -1, 0)
    assert state.check.offset == (1, -1, 0)
    activity.save_encoded_state("prepared.json")

    activity.actions.move_to_reference()

    state = activity.state()
    assert state.check.state == "pending", "should be pending"
    assert state.check.offset == (1, -1, 0), "offset should still be the same"
    assert state.check.position == state.check.initial_position, "should be at the initial position"
    activity.save_encoded_state("pending.json")

    new_position = state.check.position + Vec3(3, 2, 1)
    activity.actions.adjust_xyz(new_position)

    state = activity.state()
    assert state.check.state == "pending", "should still be pending"
    assert state.check.offset == (-2, -3, -1), "should have changed the calculated offset"
    activity.save_encoded_state("pending-modified.json")

    activity.actions.confirm()

    state = activity.state()
    assert state.check.state == "done", "should be done"
    activity.save_encoded_state("done.json")

    assert activity.is_current is False, "should have popped itself off the stack"

    assert machine.offset_ == (-2, -3, -1), "should have set the new offset on the machine"

    # Save example data
    for state in activity.recorder().unique_timeline_of(lambda s: s.check.state):
        scenario.encode_and_save(state, example_data_path / f"{state.check.state}.json")
