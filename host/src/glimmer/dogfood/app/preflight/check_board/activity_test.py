# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pathlib import Path

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Vec2
from glimmer.common.itertools_ext import first
from glimmer.common.result import Ok
from glimmer.dogfood.app.job import Board, Job
from glimmer.dogfood.app.preflight.check_fiducial import (
    CheckFiducialActivity,
    IMachineService,
    create_machine_service_stub,
)
from glimmer.dogfood.app.preflight.common.measurement import XYMeasurement
from glimmer.dogfood.framework import ApplicationScenario

from .activity import CheckBoardActivity
from .service import CheckBoardService


@pytest.fixture
def board(job: Job) -> Board:
    return first(job.boards.values())


@pytest.fixture
def machine() -> IMachineService:
    return create_machine_service_stub()


def test_check_all_workflow(
    board: Board,
    machine: IMachineService,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    # Tests the workflow where every fiducial needs to be checked.
    service = CheckBoardService.create(board, machine=machine)

    activity = scenario.launch(CheckBoardActivity(service=service), enable_recorder=True)

    state = activity.state()
    assert state.state == "checking_fiducials", "should have advanced to checking the first fiducial"
    assert state.current_check_fiducial == "FID1", "should be checking the first fiducial"
    assert state.is_optional is False, "should not be optional"
    assert all(fid.is_optional is False for fid in state.check_fiducials), "all fiducial checks should be required"

    for n in range(len(state.check_fiducials)):
        # Should have launched a CheckFiducialActivity for the fiducial
        fid_activity = scenario.activity(CheckFiducialActivity)

        state = fid_activity.state()
        assert state.state == "prepared"

        pstub.method(machine.measure_fiducial_position).return_value = Ok(
            XYMeasurement(Vec2(service.check.check_fiducials[n].initial_position))
        )

        fid_activity.actions.measure()

        state = fid_activity.state()
        assert state.state == "measured"

        fid_activity.actions.confirm_measured()

        state = fid_activity.state()
        assert state.state == "done"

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


@pytest.fixture
def confirmed_board(board: Board) -> Board:
    for fiducial in board.fiducials.values():
        fiducial.confirmed_position = fiducial.pose.world_position
        fiducial.is_position_confirmed = True
    board.is_pose_confirmed = True
    return board


def test_optional_skip(
    confirmed_board: Board,
    machine: IMachineService,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    service = CheckBoardService.create(confirmed_board, machine=machine)

    activity = scenario.launch(CheckBoardActivity(service=service), enable_recorder=True)

    state = activity.state()
    assert state.state == "ready", "should be ready since all fiducials are already confirmed"
    assert state.is_all_checks_done is False, (
        "should be false even when optional, since it's possible to start the checks"
    )
    assert state.is_optional is True, "should be optional"
    scenario.encode_and_save(state, example_data_path / "already_ready.json")


def test_cancel_before_checking_fiducials(
    confirmed_board: Board,
    machine: IMachineService,
    scenario: ApplicationScenario,
):
    service = CheckBoardService.create(confirmed_board, machine=machine)
    activity = scenario.launch(CheckBoardActivity(service=service), enable_recorder=True)

    assert activity.state().state == "ready"

    activity.actions.cancel()

    assert activity.state().was_cancelled is True
    assert scenario.state.current_activity is None


def test_cancel_during_checking_fiducials(
    board: Board,
    machine: IMachineService,
    scenario: ApplicationScenario,
):
    service = CheckBoardService.create(board, machine=machine)
    activity = scenario.launch(CheckBoardActivity(service=service), enable_recorder=True)

    assert activity.state().state == "checking_fiducials"

    fiducial_activity = scenario.activity(CheckFiducialActivity)

    fiducial_activity.actions.cancel()

    assert fiducial_activity.state().was_cancelled is True
    assert activity.state().was_cancelled is True
    assert scenario.state.current_activity is None
