# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import pytest

from glimmer.dogfood.app.job import Board, Job
from glimmer.dogfood.app.preflight.check_fiducial import MachineServiceStub
from glimmer.dogfood.framework import ApplicationScenario

from .activity import CheckBoardsActivity
from .model import CheckBoards
from .service import CheckBoardsService


@pytest.fixture
def boards(job: Job) -> Sequence[Board]:
    return list(job.boards.values())


@pytest.fixture
def machine() -> MachineServiceStub:
    return MachineServiceStub()


def test_basics(
    boards: Sequence[Board],
    machine: MachineServiceStub,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    # Tests the workflow where every fiducial needs to be checked.
    check = CheckBoards(boards=boards)
    service = CheckBoardsService(check=check, machine=machine)

    activity = scenario.launch(CheckBoardsActivity(service=service), enable_recorder=True)

    state = activity.state()

    assert state.state == "checking_boards", "should have advanced to checking the first board"
    assert state.current_board == "ring-light", "should be checking the first (and only) board"
    assert state.is_optional is False, "should not be optional"
    assert all(board.is_optional is False for board in state.boards), "all board checks should be required"

    # TODO: Test READY and DONE

    # Save example data
    for state in activity.recorder().unique_timeline_of("state"):
        scenario.encode_and_save(state, example_data_path / f"{state.state}.json")
