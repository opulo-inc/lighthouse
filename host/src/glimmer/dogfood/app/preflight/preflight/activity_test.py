# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pathlib import Path

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry.vec2 import Vec2
from glimmer.common.result import Ok
from glimmer.dogfood.app.job import Job
from glimmer.dogfood.app.job import RepositoryStub as JobRepositoryStub
from glimmer.dogfood.app.preflight.check_board import CheckBoardActivity
from glimmer.dogfood.app.preflight.check_feeder import CheckFeederActivity
from glimmer.dogfood.app.preflight.check_fiducial import CheckFiducialActivity
from glimmer.dogfood.app.preflight.common.measurement import ScalarMeasurement, XYMeasurement
from glimmer.dogfood.framework import ApplicationScenario

from .activity import PreflightActivity
from .machine_services import IMachineServices, create_machine_services_stub
from .service import PreflightService
from .step_activities import (
    CheckBoardsActivity,
    CheckBottomCameraActivity,
    CheckFeedersActivity,
    CheckMechanicalHomeActivity,
    CheckPrimaryNozzleActivity,
    CheckSecondaryNozzleActivity,
    CheckVisualHomeActivity,
    ReviewActivity,
)


@pytest.fixture
def machine(job: Job) -> IMachineServices:
    machine = create_machine_services_stub()
    pstub.method(machine.for_check_visual_home().measure_visual_home_position).return_value = Ok(
        XYMeasurement(Vec2(100, 100))
    )
    pstub.method(machine.for_check_bottom_camera().measure_bottom_camera_position).return_value = Ok(
        XYMeasurement(Vec2(50, 50))
    )
    pstub.method(machine.for_check_bottom_camera().measure_bottom_camera_pixels_per_mm).return_value = Ok(
        ScalarMeasurement(42)
    )
    pstub.method(machine.for_check_secondary_nozzle().measure_secondary_nozzle_position).return_value = Ok(
        XYMeasurement(Vec2(0, 0))
    )
    pstub.method(machine.for_check_feeders().initialize_feeders).return_value = list(job.feeders)
    pstub.method(machine.for_check_feeders().check_feeder_presence).return_value = True
    return machine


def test_full_workflow(
    job: Job,
    job_repository: JobRepositoryStub,
    scenario: ApplicationScenario,
    machine: IMachineServices,
    example_data_path: Path,
):
    service = PreflightService.create_with_persistence(
        job_repository=job_repository,
        machine=machine,
    )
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
    assert step_activity.state().state == "prepared"

    step_activity.actions.measure_position()
    step_activity.actions.confirm_measured_position()
    step_activity.actions.confirm_measured_pixels_per_mm()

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
    assert step_activity.state().state == "checking_feeders"

    # Complete each feeder
    for n in range(len(job.feeders)):
        step_activity = scenario.activity(CheckFeederActivity)
        step_activity.actions.check_pick_position()
        step_activity.actions.confirm_pick_position()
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

            pstub.method(machine.for_check_boards().measure_fiducial_position).return_value = Ok(
                XYMeasurement(fiducials[m].pose.world_position)
            )

            fid_activity.actions.measure()
            fid_activity.actions.confirm_measured()

        board_activity.actions.confirm()

    assert step_activity.state().state == "ready"
    step_activity.actions.confirm()

    # Complete review
    state = activity.state()
    assert state.current_step == "review"

    step_activity = scenario.activity(ReviewActivity)
    assert step_activity.state().state == "ready"
    step_activity.actions.confirm()

    # TODO: Check for launch flight!

    # Save example data
    for n, state in enumerate(activity.recorder().unique_timeline_of(lambda s: s.current_step)):
        scenario.encode_and_save(state, example_data_path / f"{n:02}_at_{state.current_step}.json")


def test_cancel(
    job_repository: JobRepositoryStub,
    scenario: ApplicationScenario,
    machine: IMachineServices,
):
    service = PreflightService.create_with_persistence(
        job_repository=job_repository,
        machine=machine,
    )
    activity = scenario.launch(
        PreflightActivity(
            service=service,
        ),
        enable_recorder=True,
    )

    state = activity.state()
    assert state.current_step == "check_mechanical_home"

    step_activity = scenario.activity(CheckMechanicalHomeActivity)

    step_activity.actions.cancel()

    state = activity.state()
    assert state.was_cancelled is True, "cancelling a step should have also cancelled preflight"
    assert state.current_step is None, "current step should be none when cancelled"
    assert scenario.state.current_activity is None, "should be no activity"


def test_cancel_within_check_feeders(
    job_repository: JobRepositoryStub, scenario: ApplicationScenario, machine: IMachineServices
):
    pstub.method(machine.for_check_mechanical_home().is_mechanically_homed).return_value = True
    pstub.method(machine.for_check_visual_home().is_visually_homed).return_value = True

    service = PreflightService.create_with_persistence(
        job_repository=job_repository,
        machine=machine,
    )
    activity = scenario.launch(
        PreflightActivity(
            service=service,
        ),
        enable_recorder=True,
    )

    # Skip until the check feeders step
    scenario.activity(CheckMechanicalHomeActivity).actions.skip()
    scenario.activity(CheckVisualHomeActivity).actions.skip()
    scenario.activity(CheckPrimaryNozzleActivity).actions.skip()
    scenario.activity(CheckBottomCameraActivity).actions.skip()
    scenario.activity(CheckSecondaryNozzleActivity).actions.skip()

    check_feeders_activity = scenario.activity(CheckFeedersActivity)
    check_feeders_activity.actions.start_checking()

    check_feeder_activity = scenario.activity(CheckFeederActivity)
    check_feeder_activity.actions.cancel()

    state = activity.state()
    assert state.was_cancelled is True, "cancelling within a feeder should have also cancelled preflight"
    assert state.current_step is None, "current step should be none when cancelled"
    assert scenario.state.current_activity is None, "should be no activity"
