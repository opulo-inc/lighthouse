# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.statemachine import StateEnum
from glimmer.dogfood2.app.job.models import Board
from glimmer.dogfood2.app.preflight import fiducial
from glimmer.dogfood2.app.preflight.common.check_model import BaseCheckModel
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
class Check(BaseCheckModel):
    boards: Sequence[BoardCheck]

    state: State = field(init=False, default=State.INITIAL)
    is_optional: bool = field(init=False, default=False)

    def __post_init__(self):
        for check in self.boards:
            check._on_done = self._handle_board_done  # pyright: ignore[reportPrivateUsage]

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
        return all(check.is_done for check in self.boards)

    @property
    def is_checking_boards(self) -> bool:
        return self.state == State.CHECKING_BOARDS

    @property
    def current_board(self) -> BoardCheck | None:
        if not self.is_checking_boards:
            return None

        for check in self.boards:
            if not check.is_done:
                return check

        return None

    def start_checking_boards(self):
        self.state = State.CHECKING_BOARDS
        # once checking starts, finishing this is no longer optional.
        self.is_optional = False
        self.mark_started()

    def _handle_board_done(self, check: BoardCheck):
        if check.was_cancelled:
            self.cancel()
            return

        if self.state == State.CHECKING_BOARDS and self.is_all_boards_done:
            self.finish_checking_boards()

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
        self.mark_completed()

    def skip(self):
        self.state = self.state.transition(
            State.READY,
            State.DONE,
            (self.is_optional, "must be optional"),
        )
        self.mark_skipped()

    def cancel(self):
        self.mark_cancelled()


class BoardState(StateEnum):
    INITIAL = enum.auto()
    """Step hasn't started"""

    CHECKING_FIDUCIALS = enum.auto()
    """An individual fiducial is being checked"""

    READY = enum.auto()
    """All fiducials have been checked and are ready for operator confirmation, or the board was previously checked"""

    DONE = enum.auto()


@dataclass(kw_only=True)
class BoardCheck(BaseCheckModel):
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

        for check in self.fiducials:
            if not check.is_done:
                return check

        return None

    def start_checking_fiducials(self):
        self.state = BoardState.CHECKING_FIDUCIALS
        # once checking starts, finishing this is no longer optional.
        self.is_optional = False
        self.mark_started()

    def _handle_fiducial_done(self, check: fiducial.Check):
        if check.was_cancelled:
            self.cancel()

        if self.state == BoardState.CHECKING_FIDUCIALS and self.is_all_fiducials_done:
            self.finish_checking_fiducials()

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

        self.mark_completed()
        self._notify_done()

    def skip(self):
        self.state = self.state.transition(
            BoardState.READY,
            BoardState.DONE,
            (self.is_optional, "must be optional"),
        )

        self.board.is_pose_confirmed = True

        self.mark_skipped()
        self._notify_done()

    def cancel(self):
        self.mark_cancelled()
        self._notify_done()

    def _notify_done(self):
        if self._on_done:
            self._on_done(self)
