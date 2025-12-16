# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import pytest

from glimmer.dogfood.app.job import Board, Job
from glimmer.dogfood.app.preflight.check_board.activity import CheckBoardActivity
from glimmer.dogfood.app.preflight.check_fiducial import IMachineService, create_machine_service_stub
from glimmer.dogfood.app.preflight.check_fiducial.activity import CheckFiducialActivity
from glimmer.dogfood.app.preflight.check_fiducial.model import State as CheckFiducialState
from glimmer.dogfood.framework import ApplicationScenario

from .activity import CheckBoardsActivity
from .model import CheckBoards
from .service import CheckBoardsService


@pytest.fixture
def boards(job: Job) -> Sequence[Board]:
    return list(job.boards.values())


@pytest.fixture
def machine() -> IMachineService:
    return create_machine_service_stub()


def test_basics(
    boards: Sequence[Board],
    machine: IMachineService,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    # Tests the workflow where every fiducial needs to be checked.
    check = CheckBoards(boards=boards)
    service = CheckBoardsService(check=check, machine=machine)

    activity = scenario.launch(CheckBoardsActivity(service=service), enable_recorder=True)

    state = activity.state()
    assert state.state == "checking_boards", "should have advanced to checking the first board"
    assert state.current_check_board == "ring-light", "should be checking the first (and only) board"
    assert state.is_optional is False, "should not be optional"
    assert all(board.is_optional is False for board in state.check_boards), "all board checks should be required"

    # Complete all the boards
    while (check_board_service := service.current_check_board_service) is not None:
        while (check_fiducial_service := check_board_service.current_check_fiducial_service) is not None:
            # bypass the usual workflow for fiducials
            check_fiducial_service.check.state = CheckFiducialState.MODIFIED
            scenario.activity(CheckFiducialActivity).actions.confirm_manual()
        scenario.activity(CheckBoardActivity).actions.confirm()

    assert check.is_all_checks_done is True

    state = activity.state()
    assert state.state == "ready", "should be ready, since all boards have been checked"
    assert state.current_check_board is None, "should be none since all boards are done"
    assert state.is_all_checks_done is True

    activity.actions.confirm()

    state = activity.state()
    assert state.state == "done", "should be done after confirming"

    # Save example data
    for state in activity.recorder().unique_timeline_of("state"):
        scenario.encode_and_save(state, example_data_path / f"{state.state}.json")


def test_optional_skip(
    boards: Sequence[Board], machine: IMachineService, scenario: ApplicationScenario, example_data_path: Path
):
    for board in boards:
        board.is_pose_confirmed = True

    check = CheckBoards(boards=boards)
    service = CheckBoardsService(check=check, machine=machine)

    activity = scenario.launch(CheckBoardsActivity(service=service), enable_recorder=True)

    state = activity.state()
    assert state.state == "ready", "should be ready since all boards should be optional"
    assert state.is_all_checks_done is False, "no checks have been run"
    assert state.is_optional is True, "should be optional"

    scenario.encode_and_save(state, example_data_path / "already_ready.json")

    activity.actions.skip()

    state = activity.state()
    assert state.state == "done", "should be done after skip"
    assert state.was_skipped is True
