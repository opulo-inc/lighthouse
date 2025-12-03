# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest

from glimmer.common.result import Err, Ok
from glimmer.dogfood.framework import ApplicationScenario

from . import schema as s
from .activity import CheckMechanicalHomeActivity
from .machine_service import MachineServiceStub
from .model import CheckMechanicalHome
from .service import CheckMechanicalHomeService


@pytest.fixture
def machine() -> MachineServiceStub:
    return MachineServiceStub()


@pytest.fixture
def service(machine: MachineServiceStub) -> CheckMechanicalHomeService:
    return CheckMechanicalHomeService(machine=machine, check=CheckMechanicalHome())


@pytest.fixture
def scenario() -> Generator[ApplicationScenario]:
    scenario = ApplicationScenario()

    try:
        yield scenario
    finally:
        scenario.shutdown()


def test_not_homed_workflow(
    service: CheckMechanicalHomeService,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    activity = scenario.launch(CheckMechanicalHomeActivity(service=service), enable_recorder=True)

    # Tests the workflow where the machine hasn't been homed before.
    state = activity.state()
    assert state.state == "prepared", "should have proceeded to prepared since homing is required"
    assert state.is_optional is False, "should not be optional"

    activity.actions.home()

    state = activity.state()
    assert state.state == "homed", "should have successfully homed"
    assert isinstance(state.result, s.Ok)

    activity.actions.confirm()

    state = activity.state()
    assert state.state == "done", "should be done"

    # Save example data
    for state in activity.recorder().unique_timeline_of(lambda s: s.state):
        scenario.encode_and_save(state, example_data_path / f"{state.state}.json")


def test_already_homed_skip_workflow(
    machine: MachineServiceStub,
    service: CheckMechanicalHomeService,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    # Tests the workflow where the machine has already been homed and the operator skips re-checking.
    machine.is_mechanically_homed_ = True

    activity = scenario.launch(CheckMechanicalHomeActivity(service=service))

    state = activity.state()
    assert state.state == "homed", "should be set to homed since it is already homed"
    assert state.is_optional is True, "should be optional since it was already homed"
    activity.save_encoded_state(example_data_path / "already_homed.json")

    activity.actions.skip()

    state = activity.state()
    assert state.state == "done", "should be done"
    assert state.was_skipped is True, "should be marked as skipped"


def test_already_homed_recheck_workflow(
    machine: MachineServiceStub,
    service: CheckMechanicalHomeService,
    scenario: ApplicationScenario,
):
    # Tests the workflow where the machine has already been homed and the operator rechecks
    machine.is_mechanically_homed_ = True

    activity = scenario.launch(CheckMechanicalHomeActivity(service=service))

    state = activity.state()
    assert state.state == "homed", "should be set to homed since it is already homed"
    assert state.is_optional is True, "should be optional since it was already homed"

    activity.actions.prepare()

    state = activity.state()
    assert state.state == "prepared", "should have prepared for homing"
    assert state.is_optional is False, "should no longer be optional"

    activity.actions.home()
    activity.actions.confirm()

    state = activity.state()
    assert state.state == "done", "should be done"


def test_home_error_workflow(
    machine: MachineServiceStub,
    service: CheckMechanicalHomeService,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    activity = scenario.launch(CheckMechanicalHomeActivity(service=service))

    # Setup error on home
    machine.mechanical_home_result_ = Err(RuntimeError("homing failed"))

    activity.actions.home()

    state = activity.state()
    assert state.state == "errored", "should have errored"
    assert isinstance(state.result, s.Err), "should be an error result"
    activity.save_encoded_state(example_data_path / "errored.json")

    # Clear the error, retry
    machine.mechanical_home_result_ = Ok(None)

    activity.actions.home()

    state = activity.state()
    assert state.state == "homed", "should have successfully homed"
    assert isinstance(state.result, s.Ok)

    # Confirm
    activity.actions.confirm()

    state = activity.state()
    assert state.state == "done"
