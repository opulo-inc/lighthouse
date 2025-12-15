# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from pathlib import Path

import pytest

from glimmer.common.geometry import Vec2
from glimmer.common.result import is_err, is_ok
from glimmer.dogfood.framework import ApplicationScenario

from .activity import CheckVisualHomeActivity
from .machine_service import MachineServiceStub
from .service import CheckVisualHomeService


@pytest.fixture
def machine() -> MachineServiceStub:
    return MachineServiceStub()


def test_basic_workflow(
    machine: MachineServiceStub,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    # Runs through the typical workflow where visual home is required and just requires a single, successful measurement
    # to finish
    service = CheckVisualHomeService(machine=machine)
    activity = scenario.launch(CheckVisualHomeActivity(service=service), enable_recorder=True)

    state = activity.state()
    assert state.state == "prepared", "should have prepared"
    assert state.is_optional is False, "should be required"

    machine.set_measure_result_ok_((42, 24))

    activity.actions.measure()

    state = activity.state()
    assert state.state == "measured", "should have successfully measured"
    assert state.position == (42, 24), "should be set to the result's position"
    assert state.initial_position == (0, 0), "should be the initial position"
    assert is_ok(state.result), "should be ok"

    activity.actions.confirm_measured()

    state = activity.state()
    assert state.state == "done", "should be done"
    assert state.was_manual is False, "should not be manual"

    assert activity.is_current is False, "should have popped itself off the stack"

    assert machine.confirmed_ == (42, 24), "should have saved the offset back to the machine"

    # Save example data
    for state in activity.recorder().unique_timeline_of(lambda s: s.state):
        scenario.encode_and_save(state, example_data_path / f"{state.state}.json")


def test_optional_skip(
    machine: MachineServiceStub,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    # Setup the machine to report visual home as optional
    machine.is_visually_homed_ = True
    machine.rough_ = Vec2(42, 62)

    service = CheckVisualHomeService(machine=machine)
    activity = scenario.launch(CheckVisualHomeActivity(service=service))

    state = activity.state()
    assert state.state == "prepared", "should have prepared"
    assert state.is_optional is True, "should be optional"
    assert state.position == (42, 62), "should be set to the rough position"
    activity.save_encoded_state(example_data_path / "prepared_optional.json")

    activity.actions.skip()

    state = activity.state()
    assert state.state == "done", "should be done"
    assert state.was_skipped is True, "should be marked as skipped"
    assert state.was_manual is False, "should not be marked as manual"
    activity.save_encoded_state(example_data_path / "skipped.json")

    assert activity.is_current is False, "should have popped itself off the stack"


def test_optional_recheck(
    machine: MachineServiceStub,
    scenario: ApplicationScenario,
):
    # Setup the machine to report visual home as optional
    machine.is_visually_homed_ = True
    machine.rough_ = Vec2(42, 62)

    service = CheckVisualHomeService(machine=machine)
    activity = scenario.launch(CheckVisualHomeActivity(service=service))

    state = activity.state()
    assert state.state == "prepared", "should have prepared"
    assert state.is_optional is True, "should be optional"
    assert state.position == (42, 62), "should be set to the rough position"

    machine.set_measure_result_ok_((42, 24))

    activity.actions.measure()

    state = activity.state()
    assert state.state == "measured", "should have successfully measured"
    assert state.position == (42, 24), "should be set to the result's position"
    assert state.initial_position == (42, 62), "should be the initial position"
    assert state.is_optional is False, "should no longer be optional"


def test_measure_fail_and_retry(
    machine: MachineServiceStub,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    service = CheckVisualHomeService(machine=machine)
    activity = scenario.launch(CheckVisualHomeActivity(service=service))

    machine.set_measure_result_err_("oh no")

    activity.actions.measure()

    state = activity.state()
    assert state.state == "errored", "should be set to errored"
    assert is_err(state.result), "should be an error"
    assert state.result.error.message == "oh no"
    activity.save_encoded_state(example_data_path / "errored.json")

    assert machine.measure_position_ == machine.rough_visual_home_position(), (
        "should have measured at the rough visual home position"
    )

    machine.set_measure_result_ok_((42, 24))

    activity.actions.measure()

    state = activity.state()
    assert state.state == "measured", "should be measured now that it succeeded"
    assert state.position == (42, 24), "should be the result's position"
    assert is_ok(state.result), "should be ok"


def test_measure_fail_and_manual(
    machine: MachineServiceStub,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    service = CheckVisualHomeService(machine=machine)
    activity = scenario.launch(CheckVisualHomeActivity(service=service))

    machine.set_measure_result_err_("oh no")

    activity.actions.measure()

    state = activity.state()
    assert state.state == "errored", "should be errored"
    assert is_err(state.result), "should be an error"

    activity.actions.adjust_position(position=(20, 40))
    activity.actions.confirm_manual()

    state = activity.state()
    assert state.state == "done", "should be done"
    assert state.position == (20, 40), "should be set to the manual position"
    assert state.was_manual is True, "should be marked manual"
    activity.save_encoded_state(example_data_path / "confirmed_manual.json")


def test_position_behavior(
    machine: MachineServiceStub,
    scenario: ApplicationScenario,
):
    machine.rough_ = Vec2(42, 24)
    service = CheckVisualHomeService(machine=machine)
    activity = scenario.launch(CheckVisualHomeActivity(service=service))

    def measure_side_effect_(m: MachineServiceStub):
        m.head_position_ = Vec2(12, 21)

    machine.measure_side_effect_ = measure_side_effect_

    machine.set_measure_result_err_("oh no")

    activity.actions.measure()

    state = activity.state()
    assert state.state == "errored", "should be errored"
    assert is_err(state.result), "should be an error"
    assert state.position == state.initial_position, "should have moved back to the initial position"
    assert machine.head_position_ == state.initial_position, "should have moved back to the initial position"

    activity.actions.adjust_position(position=(20, 40))

    assert activity.state().position == (20, 40), "should have moved to the adjusted position"
    assert machine.head_position_ == (20, 40), "should have moved to the adjusted position"

    activity.actions.measure()
    assert activity.state().position == (20, 40), "should have returned to the adjusted position"
    assert machine.head_position_ == (20, 40), "should have returned to the adjusted position"

    machine.set_measure_result_ok_((22, 44))

    activity.actions.measure()

    assert activity.state().position == (22, 44), "should have moved to the measured position"
    assert machine.head_position_ == (22, 44), "should have moved to the measured position"
