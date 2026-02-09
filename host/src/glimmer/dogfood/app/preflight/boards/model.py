# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from typing import ClassVar, Final

from glimmer.common.statemachine import InvalidStateError, StateEnum
from glimmer.dogfood.app.job.models import Board
from glimmer.dogfood.app.preflight import check, fiducial
from glimmer.pnp.board_pose import BoardPose


class State(StateEnum):
    INITIAL = enum.auto()
    """Step hasn't started"""

    CHECKING_BOARDS = enum.auto()
    """An individual board is being checked"""

    READY = enum.auto()
    """All boards have been checked and are ready for operator confirmation, or the boards were previously checked"""

    DONE = enum.auto()


@dataclass(kw_only=True)
class Check(check.Check):
    NAME: ClassVar[str] = "boards"

    boards: Sequence[BoardCheck]

    state: State = field(init=False, default=State.INITIAL)
    is_optional: bool = field(init=False, default=False)

    def __post_init__(self):
        for board in self.boards:
            board._on_done = self._handle_board_done  # pyright: ignore[reportPrivateUsage]

        if self.is_ready_for_flight:
            self.state = State.READY
            self.is_optional = True

    @classmethod
    def create(cls, boards: Iterable[Board]):
        return cls(boards=[BoardCheck(board=board_) for board_ in boards])

    @property
    def is_ready_for_flight(self) -> bool:
        return all(board.is_ready_for_flight for board in self.boards)

    @property
    def is_all_boards_done(self) -> bool:
        return all(board.is_done for board in self.boards)

    @property
    def is_checking_boards(self) -> bool:
        return self.state == State.CHECKING_BOARDS

    @property
    def current_board(self) -> BoardCheck | None:
        if not self.is_checking_boards:
            return None

        for board in self.boards:
            if not board.is_done:
                return board

        return None

    @property
    def expect_current_board(self) -> BoardCheck:
        if (board := self.current_board) is None:
            msg = "no current board"
            raise InvalidStateError(msg)
        return board

    def start_checking_boards(self):
        self.state = State.CHECKING_BOARDS
        # once checking starts, finishing this is no longer optional.
        self.is_optional = False
        self.advance()

    def advance(self):
        if self.state != State.CHECKING_BOARDS:
            return

        if self.is_all_boards_done:
            self.finish_checking_boards()
            return

        if (current_board := self.current_board) is None:
            return

        if current_board.state == BoardState.INITIAL:
            current_board.start_checking_fiducials()

    def _handle_board_done(self, board: BoardCheck):
        self.advance()

    def finish_checking_boards(self):
        self.state = self.state.transition(
            ...,
            State.READY,
            (self.is_all_boards_done, "all checks must be complete"),
        )

    def confirm(self):
        self.state = self.state.transition(
            State.READY,
            State.DONE,
        )
        self.outcome = check.Outcome.COMPLETED

    def skip(self):
        self.state = self.state.transition(
            State.READY,
            State.DONE,
            (self.is_optional, "must be optional"),
        )
        self.outcome = check.Outcome.SKIPPED


class BoardState(StateEnum):
    INITIAL = enum.auto()
    """Step hasn't started"""

    CHECKING_FIDUCIALS = enum.auto()
    """An individual fiducial is being checked"""

    READY = enum.auto()
    """All fiducials have been checked and are ready for operator confirmation, or the board was previously checked"""

    DONE = enum.auto()


@dataclass(kw_only=True)
class BoardCheck(check.Check):
    NAME: ClassVar[str] = "board"

    board: Final[Board]

    state: BoardState = field(init=False, default=BoardState.INITIAL)
    fiducials: Sequence[fiducial.Check] = field(init=False)
    calculated_pose: BoardPose | None = field(init=False, default=None)
    is_optional: bool = field(init=False, default=False)

    _on_done: Callable[[BoardCheck], None] | None = field(init=False, default=None, repr=False)

    def __post_init__(self):
        self.fiducials = [
            fiducial.Check(
                fiducial=fiducial_,
                on_done=self._handle_fiducial_done,
            )
            for fiducial_ in self.board.fiducials_for_preflight
        ]

        if self.is_ready_for_flight:
            self.state = BoardState.READY
            self.is_optional = True

    @property
    def name(self) -> str:
        return self.board.name

    @property
    def position(self):
        pose = self.calculated_pose or self.board.pose
        return pose.world_position

    @property
    def rotation(self):
        pose = self.calculated_pose or self.board.pose
        return pose.world_rotation

    @property
    def is_ready_for_flight(self) -> bool:
        return self.board.is_ready_for_flight

    @property
    def is_all_fiducials_done(self) -> bool:
        return all(check.is_done for check in self.fiducials)

    @property
    def is_checking_fiducials(self) -> bool:
        return self.state == BoardState.CHECKING_FIDUCIALS

    @property
    def current_fiducial(self) -> fiducial.Check | None:
        if not self.is_checking_fiducials:
            return None

        for fiducial_ in self.fiducials:
            if not fiducial_.is_done:
                return fiducial_

        return None

    @property
    def expect_current_fiducial(self) -> fiducial.Check:
        if (fiducial := self.current_fiducial) is None:
            msg = "no current fiducial"
            raise InvalidStateError(msg)
        return fiducial

    def start_checking_fiducials(self):
        self.state = BoardState.CHECKING_FIDUCIALS
        # once checking starts, finishing this is no longer optional.
        self.is_optional = False

        assert self.current_fiducial is not None
        self.current_fiducial.start()

    def _handle_fiducial_done(self, fiducial_: fiducial.Check):
        if self.state == BoardState.CHECKING_FIDUCIALS:
            if self.is_all_fiducials_done:
                self.finish_checking_fiducials()
                return

            if (fiducial := self.current_fiducial) is not None:
                fiducial.start()
                return

    def finish_checking_fiducials(self):
        self.state = self.state.transition(
            ...,
            BoardState.READY,
            (self.is_all_fiducials_done, "all checks must be complete"),
        )

        self.calculated_pose = self.board.calculate_pose()

    def confirm(self):
        self.state = self.state.transition(
            BoardState.READY,
            BoardState.DONE,
            (
                self.calculated_pose is not None,
                "must have a calculated pose",
            ),
        )

        assert self.calculated_pose is not None

        self.board.pose = self.calculated_pose
        self.board.is_pose_confirmed = True

        self.outcome = check.Outcome.COMPLETED
        self._notify_done()

    def skip(self):
        self.state = self.state.transition(
            BoardState.READY,
            BoardState.DONE,
            (self.is_optional, "must be optional"),
        )

        self.board.is_pose_confirmed = True

        self.outcome = check.Outcome.SKIPPED
        self._notify_done()

    def _notify_done(self):
        if self._on_done:
            self._on_done(self)
