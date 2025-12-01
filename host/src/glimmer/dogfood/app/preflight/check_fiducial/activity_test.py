# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from collections.abc import Generator

import pytest

import glimmer.dogfood.app.job
from glimmer.common import resources
from glimmer.common.itertools_ext import first
from glimmer.common.result import is_err, is_ok
from glimmer.dogfood.app.job import Fiducial, Job
from glimmer.dogfood.app.preflight.check_fiducial.model import CheckFiducial
from glimmer.dogfood.framework import ApplicationScenario

from .activity import CheckFiducialActivity
from .machine_service import MachineServiceStub
from .service import CheckFiducialService


@pytest.fixture
def job_repository() -> glimmer.dogfood.app.job.RepositoryStub:
    return glimmer.dogfood.app.job.RepositoryStub.create(
        glimmer.dogfood.app.job.TOMLRepository.create_and_load(
            resources.path("configs/ring-light-two/job.toml"),
        )
    )


@pytest.fixture
def job(job_repository: glimmer.dogfood.app.job.RepositoryStub) -> Job:
    return job_repository.get()


@pytest.fixture
def fiducial(job: Job) -> Fiducial:
    return first(first(job.boards.values()).fiducials.values())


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


def test_basic_workflow(fiducial: Fiducial, machine: MachineServiceStub, scenario: ApplicationScenario):
    # Runs through the typical workflow with a single, successful measurement
    rough_xy = fiducial.pose.world_position

    check = CheckFiducial(fiducial=fiducial)
    service = CheckFiducialService(check=check, machine=machine)
    activity = scenario.launch(CheckFiducialActivity(service=service))

    state = activity.state()
    assert state.check.state == "prepared", "should have prepared"
    assert state.check.is_optional is False, "should be required"
    activity.save_encoded_state("prepared.json")

    machine.set_measure_result_ok_((42, 24))

    activity.actions.measure()

    state = activity.state()
    assert state.check.state == "measured", "should have successfully measured"
    assert state.check.xy == (42, 24), "should be set to the result's xy"
    assert state.check.initial_xy == rough_xy, "should be the initial xy"
    assert is_ok(state.check.result), "should be ok"
    activity.save_encoded_state(dest="measured.json")

    activity.actions.confirm_measured()

    state = activity.state()
    assert state.check.state == "done", "should be done"
    assert state.check.was_manual is False, "should not be manual"
    activity.save_encoded_state(dest="done-measured.json")

    assert activity.is_current is False, "should have popped itself off the stack"

    assert fiducial.is_position_confirmed is True, "should have confirmed the fiducial"
    assert fiducial.confirmed_position == (42, 24), "should have set the confirmed position"


def test_measure_fail_and_manual(fiducial: Fiducial, machine: MachineServiceStub, scenario: ApplicationScenario):
    check = CheckFiducial(fiducial=fiducial)
    service = CheckFiducialService(check=check, machine=machine)
    activity = scenario.launch(CheckFiducialActivity(service=service))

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

    assert fiducial.is_position_confirmed is True, "should have confirmed the fiducial"
    assert fiducial.confirmed_position == (20, 40), "should have set the confirmed position"
