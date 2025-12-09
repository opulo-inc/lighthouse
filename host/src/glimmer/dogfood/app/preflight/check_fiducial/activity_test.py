# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from pathlib import Path

import pytest

from glimmer.common.itertools_ext import first
from glimmer.common.result import is_err, is_ok
from glimmer.dogfood.app.job import Fiducial, Job
from glimmer.dogfood.app.preflight.check_fiducial.model import CheckFiducial
from glimmer.dogfood.framework import ApplicationScenario

from .activity import CheckFiducialActivity
from .machine_service import MachineServiceStub
from .service import CheckFiducialService


@pytest.fixture
def fiducial(job: Job) -> Fiducial:
    return first(first(job.boards.values()).fiducials.values())


@pytest.fixture
def machine() -> MachineServiceStub:
    return MachineServiceStub()


def test_basic_workflow(
    fiducial: Fiducial,
    machine: MachineServiceStub,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    # Runs through the typical workflow with a single, successful measurement
    rough_position = fiducial.pose.world_position

    check = CheckFiducial(fiducial=fiducial)
    service = CheckFiducialService(check=check, machine=machine)
    activity = scenario.launch(CheckFiducialActivity(service=service), enable_recorder=True)

    state = activity.state()
    assert state.check.state == "prepared", "should start with prepared"
    assert state.check.is_optional is False, "should be required"

    machine.set_measure_result_ok_((42, 24))

    activity.actions.measure()

    state = activity.state()
    assert state.check.state == "measured", "should have successfully measured"
    assert state.check.position == (42, 24), "should be set to the result's position"
    assert state.check.initial_position == rough_position, "should be the initial position"
    assert is_ok(state.check.result), "should be ok"

    activity.actions.confirm_measured()

    state = activity.state()
    assert state.check.state == "done", "should be done"
    assert state.check.was_manual is False, "should not be manual"

    assert activity.is_current is False, "should have popped itself off the stack"

    assert fiducial.is_position_confirmed is True, "should have confirmed the fiducial"
    assert fiducial.confirmed_position == (42, 24), "should have set the confirmed position"

    # Save example data
    for state in activity.recorder().unique_timeline_of(lambda s: s.check.state):
        scenario.encode_and_save(state, example_data_path / f"{state.check.state}.json")


def test_measure_fail_and_manual(
    fiducial: Fiducial,
    machine: MachineServiceStub,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    check = CheckFiducial(fiducial=fiducial)
    service = CheckFiducialService(check=check, machine=machine)
    activity = scenario.launch(CheckFiducialActivity(service=service), enable_recorder=True)

    machine.set_measure_result_err_("oh no")

    activity.actions.measure()

    state = activity.state()
    assert state.check.state == "failed"
    assert is_err(state.check.result), "should be an error"
    activity.save_encoded_state(example_data_path / f"{state.check.state}.json")

    activity.actions.adjust_position(position=(20, 40))
    activity.actions.confirm_manual()

    state = activity.state()
    assert state.check.state == "done", "should be done"
    assert state.check.position == (20, 40), "should be set to the manual position"
    assert state.check.was_manual is True, "should be marked manual"
    activity.save_encoded_state(example_data_path / f"{state.check.state}_manual.json")

    assert fiducial.is_position_confirmed is True, "should have confirmed the fiducial"
    assert fiducial.confirmed_position == (20, 40), "should have set the confirmed position"


def test_optional_skip(
    fiducial: Fiducial,
    machine: MachineServiceStub,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    fiducial.confirmed_position = fiducial.pose.world_position
    fiducial.is_position_confirmed = True

    check = CheckFiducial(fiducial=fiducial)
    service = CheckFiducialService(check=check, machine=machine)
    activity = scenario.launch(CheckFiducialActivity(service=service), enable_recorder=True)

    state = activity.state()
    assert state.check.state == "prepared", "should start at prepared when optional"
    assert state.check.is_optional is True, "should be optional"
    activity.save_encoded_state(example_data_path / f"{state.check.state}_optional.json")

    activity.actions.skip()

    state = activity.state()
    assert state.check.state == "done", "should be done after skip()"
    assert state.check.was_skipped is True
