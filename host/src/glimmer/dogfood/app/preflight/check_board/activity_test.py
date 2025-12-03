# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pathlib import Path

import pytest

from glimmer.common import resources
from glimmer.common.itertools_ext import first
from glimmer.dogfood.app.job import Board, Job
from glimmer.dogfood.app.job import RepositoryStub as JobRepositoryStub
from glimmer.dogfood.app.job import TOMLRepository as JobTOMLRepository
from glimmer.dogfood.app.preflight.check_fiducial import CheckFiducialActivity, MachineServiceStub
from glimmer.dogfood.framework import ApplicationScenario

from .activity import CheckBoardActivity
from .model import CheckBoard
from .service import CheckBoardService


@pytest.fixture
def job_repository() -> JobRepositoryStub:
    return JobRepositoryStub.create(
        JobTOMLRepository.create_and_load(
            resources.path("configs/ring-light-two/job.toml"),
        )
    )


@pytest.fixture
def job(job_repository: JobRepositoryStub) -> Job:
    return job_repository.get()


@pytest.fixture
def board(job: Job) -> Board:
    return first(job.boards.values())


@pytest.fixture
def machine() -> MachineServiceStub:
    return MachineServiceStub()


def test_check_all_workflow(board: Board, machine: MachineServiceStub, example_data_path: Path):
    # Tests the workflow where every fiducial needs to be checked.
    check = CheckBoard(board=board)
    service = CheckBoardService(check=check, machine=machine)

    scenario = ApplicationScenario()
    activity = scenario.launch(CheckBoardActivity(service=service), enable_recorder=True)

    state = activity.state()
    assert state.state == "checking_fiducials", "should have advanced to checking the first fiducial"
    assert state.current_fiducial == "FID1", "should be checking the first fiducial"
    assert state.is_optional is False, "should not be optional"
    assert all(fid.is_optional is False for fid in state.fiducials), "all fiducial checks should be required"

    for n in range(len(state.fiducials)):
        # Should have launched a CheckFiducialActivity for the fiducial
        fid_activity = scenario.activity(CheckFiducialActivity)

        state = fid_activity.state()
        assert state.check.state == "prepared"

        machine.set_measure_result_ok_(service.check.fiducials[n].initial_xy)
        fid_activity.actions.measure()

        state = fid_activity.state()
        assert state.check.state == "measured"

        fid_activity.actions.confirm_measured()

        state = fid_activity.state()
        assert state.check.state == "done"

    # At this point all fiducials should be measured and a pose should have been calculated

    state = activity.state()
    assert state.state == "ready", "should be ready, pending operator confirmation"
    assert state.has_calculated_pose is True, "should have a calculated pose"
    assert state.is_all_checks_done is True, "all checks should be done"

    activity.actions.confirm()

    state = activity.state()
    assert state.state == "done", "should be done"
    assert board.is_pose_confirmed is True, "should have confirmed the pose"

    # Save example data
    for state in activity.recorder().unique_timeline_of("state"):
        scenario.encode_and_save(state, example_data_path / f"{state.state}.json")
