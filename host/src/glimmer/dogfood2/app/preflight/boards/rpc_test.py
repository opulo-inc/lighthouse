# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

import pytest

from glimmer.dogfood2.app import job
from glimmer.dogfood2.app.preflight.check_repository import CheckRepositoryStub
from glimmer.dogfood2.app.preflight.fiducial.machine import IMachine, create_machine_stub

from . import model
from .rpc import BoardsRPC, Check, CurrentBoardRPC
from .service import Service


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@dataclass
class App:
    machine: IMachine
    job: job.RepositoryStub
    _check: CheckRepositoryStub | None = None

    @property
    def boards(self) -> list[job.Board]:
        return list(self.job.get().enabled_boards)

    @property
    def check(self) -> CheckRepositoryStub:
        if not self._check:
            self._check = CheckRepositoryStub(
                value=model.Check.create(
                    boards=self.boards,
                )
            )
        return self._check

    def confirm_all_boards(self):
        assert self._check is None, (
            "must be called before the repository is used, otherwise it will not have any effect"
        )

        for board in self.boards:
            for fiducial in board.fiducials.values():
                fiducial.confirmed_position = fiducial.position

            board.pose = board.calculate_pose()
            board.is_pose_confirmed = True

            assert board.is_ready_for_flight is True

    def service(self) -> Service:
        return Service(
            machine=self.machine,
            repository=self.check,
            job=self.job,
        )

    def controller(self) -> BoardsRPC:
        return BoardsRPC(create_service=self.service)

    def current_board_controller(self) -> CurrentBoardRPC:
        return CurrentBoardRPC(create_service=self.service)


@pytest.fixture
def app(machine: IMachine, example_job_repository: job.RepositoryStub) -> App:
    return App(
        machine=machine,
        job=example_job_repository,
    )


def test_get(app: App):
    controller = app.controller()
    response = controller.get()

    assert isinstance(response, Check)
    assert response.state == "initial"
    assert response.current_board is None
    assert len(response.boards) == 1
    assert response.is_optional is False


def test_check_all_flow(
    app: App,
):
    controller = app.controller()

    controller.start()
    controller.start_checking()

    check = controller.get()
    assert check.state == "checking_boards"
    assert check.current_board == "ring-light"
    assert check.is_done is False
    assert check.is_all_boards_done is False

    board_names = [board.name for board in check.boards]

    for n, board_name in enumerate(board_names):
        board_controller = app.current_board_controller()
        board_controller.start()

        board = board_controller.get()
        assert board.name == board_name
        assert board.state == "initial"

        board_controller.start_checking()

        board = board_controller.get()
        assert board.state == "checking_fiducials"
        assert board.current_fiducial == "FID1"
        assert board.is_all_fiducials_done is False
        assert board.has_calculated_pose is False
        assert board.is_done is False

        fiducial_names = [fiducial.name for fiducial in board.fiducials]

        for fiducial_name in fiducial_names:
            board = board_controller.get()
            assert board.current_fiducial == fiducial_name

            # NOTE: Bypassing fiducial RPC stuff, since it's tested in its own module.
            fiducial_service = board_controller.service.current_fiducial
            assert fiducial_service is not None

            fiducial_service.start()
            fiducial_service.move_to_start()
            fiducial_service.confirm_manual()

        board = board_controller.get()
        assert board.state == "ready"
        assert board.current_fiducial is None
        assert board.is_all_fiducials_done is True
        assert board.has_calculated_pose is True
        assert board.is_done is False

        board_controller.confirm()

        # NOTE: Can't check the  board controller's done state directly since current_board will have advanced.

        assert app.job.save_count_ == n + 1, "job repository should be saved after each board confirmation"

    # All boards should now be done.
    check = controller.get()
    assert check.state == "ready"
    assert check.current_board is None
    assert check.is_all_boards_done is True

    controller.confirm()

    check = controller.get()
    assert check.is_done is True
    assert check.state == "done"
    assert check.outcome == "completed"


def test_skip_all_flow(app: App):
    app.confirm_all_boards()

    controller = app.controller()
    controller.start()

    check = controller.get()
    assert check.state == "ready", "should skip directly to ready state if all boards are ready for flight"
    assert check.current_board is None
    assert check.is_optional is True, "should be optional since all boards are ready for flight"

    controller.skip()

    check = controller.get()
    assert check.state == "done", "check should be done after skipping"
    assert check.outcome == "skipped"

    assert app.job.save_count_ == 0, "job repository should not be saved when skipping"


def test_optional_skip_individual_flow(app: App):
    app.confirm_all_boards()

    controller = app.controller()
    controller.start()
    controller.start_checking()

    check = controller.get()
    assert check.state == "checking_boards"
    assert check.current_board is not None, "should be checking a board"
    assert check.is_optional is False, "should no longer be optional once checking has started"

    board_names = [board.name for board in check.boards]

    for board_name in board_names:
        board_controller = app.current_board_controller()
        board = board_controller.get()
        assert board.name == board_name

        board_controller.start()

        board = board_controller.get()
        assert board.is_ready_for_flight is True
        assert board.is_optional is True

        board_controller.skip()

    check = controller.get()
    assert check.state == "ready"
    assert check.current_board is None
    assert check.is_all_boards_done is True

    controller.confirm()
    check = controller.get()
    assert check.state == "done"
    assert check.outcome == "completed", "should still be completed as long as the whole check wasn't skipped"

    assert app.job.save_count_ == 0, "job repository should not be saved when skipping individual boards"
