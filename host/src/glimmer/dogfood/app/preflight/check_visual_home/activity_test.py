# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from collections.abc import Generator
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
    # Runs through the typical workflow where visual home is required and just requires a single, successful measurement
    # to finish
    service = CheckVisualHomeService(machine=machine)
    activity = scenario.launch(CheckVisualHomeActivity(service=service), enable_recorder=True)

    state = activity.state()
    assert state.check.state == "prepared", "should have prepared"
    assert state.check.is_optional is False, "should be required"

    machine.set_measure_result_ok_((42, 24))

    activity.actions.measure()

    state = activity.state()
    assert state.check.state == "measured", "should have successfully measured"
    assert state.check.xy == (42, 24), "should be set to the result's xy"
    assert state.check.rough_xy == (0, 0), "should be the initial xy"
    assert is_ok(state.check.result), "should be ok"

    activity.actions.confirm_measured()

    state = activity.state()
    assert state.check.state == "done", "should be done"
    assert state.check.was_manual is False, "should not be manual"

    assert activity.is_current is False, "should have popped itself off the stack"

    assert machine.confirmed_ == (42, 24), "should have saved the offset back to the machine"

    # Save example data
    for state in activity.recorder().unique_timeline_of(lambda s: s.check.state):
        scenario.encode_and_save(state, example_data_path / f"{state.check.state}.json")


def test_optional_skip(
    machine: MachineServiceStub,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    # Setup the machine to report visual home as optional
    machine.is_visually_homed_ = True
    machine.rough_xy_ = Vec2(42, 62)

    service = CheckVisualHomeService(machine=machine)
    activity = scenario.launch(CheckVisualHomeActivity(service=service))

    state = activity.state()
    assert state.check.state == "prepared", "should have prepared"
    assert state.check.is_optional is True, "should be optional"
    assert state.check.xy == (42, 62), "should be set to the rough xy"
    activity.save_encoded_state(example_data_path / "prepared_optional.json")

    activity.actions.skip()

    state = activity.state()
    assert state.check.state == "done", "should be done"
    assert state.check.was_skipped is True, "should be marked as skipped"
    assert state.check.was_manual is False, "should not be marked as manual"
    activity.save_encoded_state(example_data_path / "skipped.json")

    assert activity.is_current is False, "should have popped itself off the stack"


def test_optional_recheck(
    machine: MachineServiceStub,
    scenario: ApplicationScenario,
):
    # Setup the machine to report visual home as optional
    machine.is_visually_homed_ = True
    machine.rough_xy_ = Vec2(42, 62)

    service = CheckVisualHomeService(machine=machine)
    activity = scenario.launch(CheckVisualHomeActivity(service=service))

    state = activity.state()
    assert state.check.state == "prepared", "should have prepared"
    assert state.check.is_optional is True, "should be optional"
    assert state.check.xy == (42, 62), "should be set to the rough xy"

    machine.set_measure_result_ok_((42, 24))

    activity.actions.measure()

    state = activity.state()
    assert state.check.state == "measured", "should have successfully measured"
    assert state.check.xy == (42, 24), "should be set to the result's xy"
    assert state.check.rough_xy == (42, 62), "should be the initial xy"
    assert state.check.is_optional is False, "should no longer be optional"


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
    assert state.check.state == "modified", "should be set to modified, since measure failed"
    assert is_err(state.check.result), "should be an error"
    assert state.check.result.error.message == "oh no"
    activity.save_encoded_state(example_data_path / "modified_errored.json")

    machine.set_measure_result_ok_((42, 24))

    activity.actions.measure()

    state = activity.state()
    assert state.check.state == "measured", "should be measured now that it succeeded"
    assert state.check.xy == (42, 24), "should be the result's xy"
    assert is_ok(state.check.result), "should be ok"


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
    assert state.check.state == "modified", "should be set to modified, since measure failed"
    assert is_err(state.check.result), "should be an error"

    activity.actions.adjust_xy(xy=(20, 40))
    activity.actions.confirm_manual()

    state = activity.state()
    assert state.check.state == "done", "should be done"
    assert state.check.xy == (20, 40), "should be set to the manual xy"
    assert state.check.was_manual is True, "should be marked manual"
    activity.save_encoded_state(example_data_path / "confirmed_manual.json")
