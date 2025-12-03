# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pathlib import Path

import pytest

from glimmer.common import resources
from glimmer.dogfood.app.job import Job
from glimmer.dogfood.app.job import RepositoryStub as JobRepositoryStub
from glimmer.dogfood.app.job import TOMLRepository as JobTOMLRepository
from glimmer.dogfood.app.preflight.check_board import CheckBoardActivity
from glimmer.dogfood.app.preflight.check_boards import CheckBoardsActivity
from glimmer.dogfood.app.preflight.check_bottom_camera import CheckBottomCameraActivity
from glimmer.dogfood.app.preflight.check_feeder import CheckFeederActivity
from glimmer.dogfood.app.preflight.check_feeders import CheckFeedersActivity
from glimmer.dogfood.app.preflight.check_fiducial import CheckFiducialActivity
from glimmer.dogfood.app.preflight.check_mechanical_home import CheckMechanicalHomeActivity
from glimmer.dogfood.app.preflight.check_primary_nozzle import CheckPrimaryNozzleActivity
from glimmer.dogfood.app.preflight.check_secondary_nozzle import CheckSecondaryNozzleActivity
from glimmer.dogfood.app.preflight.check_visual_home import CheckVisualHomeActivity
from glimmer.dogfood.framework import ApplicationScenario

from .activity import PreflightActivity
from .factories import create_preflight_service
from .machine_services import MachineServicesStub
from .step_activities import StepActivityStub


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


def test_full_workflow(job_repository: JobRepositoryStub, example_data_path: Path):
    job = job_repository.get()

    machine = MachineServicesStub()
    machine.for_check_visual_home_.set_measure_result_ok_((100, 100))
    machine.for_check_bottom_camera_.set_measure_position_result_ok_((50, 50))
    machine.for_check_bottom_camera_.set_measure_pixels_per_mm_result_ok_(42)
    machine.for_check_secondary_nozzle_.set_measure_result_ok_((0, 0))
    machine.for_check_feeders_.present_feeders_ = list(job.feeders)

    service = create_preflight_service(
        job_repository=job_repository,
        machine_services=machine,
    )

    scenario = ApplicationScenario()
    activity = scenario.launch(
        PreflightActivity(
            service=service,
        ),
        enable_recorder=True,
    )

    state = activity.state()
    assert state.current_step == "check_mechanical_home"

    # Complete mechanical home
    step_activity = scenario.activity(CheckMechanicalHomeActivity)
    step_activity.actions.home()
    step_activity.actions.confirm()

    # Complete visual home
    state = activity.state()
    assert state.current_step == "check_visual_home"

    step_activity = scenario.activity(CheckVisualHomeActivity)

    step_activity.actions.measure()
    step_activity.actions.confirm_measured()

    # Complete primary nozzle
    state = activity.state()
    assert state.current_step == "check_primary_nozzle"

    step_activity = scenario.activity(CheckPrimaryNozzleActivity)

    step_activity.actions.move_to_reference()
    step_activity.actions.confirm()

    # Complete bottom camera
    state = activity.state()
    assert state.current_step == "check_bottom_camera"

    step_activity = scenario.activity(CheckBottomCameraActivity)
    assert step_activity.state().check.state == "prepared"

    step_activity.actions.measure_position()
    step_activity.actions.confirm_position()
    step_activity.actions.confirm_pixels_per_mm()

    # Complete secondary nozzle
    state = activity.state()
    assert state.current_step == "check_secondary_nozzle"

    step_activity = scenario.activity(CheckSecondaryNozzleActivity)

    step_activity.actions.measure()
    step_activity.actions.confirm_measured()

    # Complete feeders
    state = activity.state()
    assert state.current_step == "check_feeders"

    step_activity = scenario.activity(CheckFeedersActivity)
    assert step_activity.state().state == "checking"

    # Complete each feeder
    for n in range(len(job.feeders)):
        step_activity = scenario.activity(CheckFeederActivity)
        step_activity.actions.check_pick_xyz()
        step_activity.actions.confirm_pick_xyz()
        assert job_repository.save_count_ == n + 1, "should have saved the job after feeder confirmation"

    step_activity = scenario.activity(CheckFeedersActivity)
    assert step_activity.state().state == "ready"

    step_activity.actions.confirm()

    # Complete boards
    state = activity.state()
    assert state.current_step == "check_boards"

    step_activity = scenario.activity(CheckBoardsActivity)
    assert step_activity.state().state == "checking_boards"

    # Complete each board
    boards = list(job.boards.values())
    job_repository.save_count_ = 0

    for n in range(len(boards)):
        fiducials = list(boards[n].fiducials_for_preflight)

        board_activity = scenario.activity(CheckBoardActivity)
        assert board_activity.state().state == "checking_fiducials"

        for m in range(len(fiducials)):
            fid_activity = scenario.activity(CheckFiducialActivity)

            machine.for_check_boards_.set_measure_result_ok_(fiducials[m].pose.world_position)

            fid_activity.actions.measure()
            fid_activity.actions.confirm_measured()

        board_activity.actions.confirm()

    assert step_activity.state().state == "ready"
    step_activity.actions.confirm()

    # Complete review
    state = activity.state()
    assert state.current_step == "review"

    # TODO: Currently stubbed out
    step_activity = scenario.activity(StepActivityStub)
    assert step_activity.state() == "review"

    step_activity.actions.skip()

    # Save example data
    for n, state in enumerate(activity.recorder().unique_timeline_of(lambda s: s.current_step)):
        scenario.encode_and_save(state, example_data_path / f"{n:02}_at_{state.current_step}.json")
