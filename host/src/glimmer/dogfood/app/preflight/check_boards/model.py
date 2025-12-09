# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Final, override

from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.job.models import Board
from glimmer.dogfood.app.preflight.check_board import CheckBoard
from glimmer.dogfood.app.preflight.common.step_observer import IStepObserver


class State(StateEnum):
    INITIAL = enum.auto()
    """Step hasn't started"""

    CHECKING_BOARDS = enum.auto()
    """An individual board is being checked"""

    READY = enum.auto()
    """All boards have been checked and are ready for operator confirmation, or the boards were previously checked"""

    DONE = enum.auto()


@dataclass(kw_only=True, slots=True)
class CheckBoards:
    boards: Final[Sequence[Board]]

    step_observer: IStepObserver | None = None

    state: State = field(init=False, default=State.INITIAL)
    check_boards: Sequence[CheckBoard] = field(init=False)

    was_skipped: bool = field(init=False, default=False)
    is_optional: bool = field(init=False, default=False)

    def __post_init__(self):
        if self.is_ready_for_flight:
            self.state = State.READY
            self.is_optional = True

        self.check_boards = []
        for board in self.boards:
            check = CheckBoard(board=board)
            check.step_observer = _CheckBoardStepObserver(
                parent=self,
                check=check,
            )
            self.check_boards.append(check)

    @property
    def is_done(self) -> bool:
        return self.state == State.DONE

    @property
    def is_ready_for_flight(self) -> bool:
        return all(board.is_ready_for_flight for board in self.boards)

    @property
    def is_all_checks_done(self) -> bool:
        return all(check.is_done for check in self.check_boards)

    @property
    def is_checking_boards(self) -> bool:
        return self.state == State.CHECKING_BOARDS

    @property
    def current_check_board(self) -> CheckBoard | None:
        if not self.is_checking_boards:
            return None

        for check in self.check_boards:
            if not check.is_done:
                return check

        return None

    def start_checking_boards(self):
        self.state = State.CHECKING_BOARDS
        # once checking starts, finishing this is no longer optional.
        self.is_optional = False

    def handle_check_board_cancelled(self, check: CheckBoard):
        # TODO: Cancel self
        pass

    def handle_check_board_complete(self, check: CheckBoard):
        if self.state == State.CHECKING_BOARDS and self.is_all_checks_done:
            self.finish_checking_board()

    def handle_check_board_skipped(self, check: CheckBoard):
        self.handle_check_board_complete(check)

    def finish_checking_board(self):
        self.state = self.state.transition(
            ...,
            State.READY,
            (self.is_all_checks_done, "all checks must be complete"),
        )

    def confirm(self):
        self.state = self.state.transition(
            State.READY,
            State.DONE,
        )

        self.was_skipped = False

        if self.step_observer:
            self.step_observer.on_complete()

    def skip(self):
        self.state = self.state.transition(
            State.READY,
            State.DONE,
            (self.is_optional, "must be optional"),
        )

        self.was_skipped = True

        if self.step_observer:
            self.step_observer.on_skip()


@dataclass(kw_only=True, slots=True, frozen=True)
class _CheckBoardStepObserver(IStepObserver):
    parent: CheckBoards
    check: CheckBoard

    @override
    def on_cancel(self):
        self.parent.handle_check_board_cancelled(self.check)

    @override
    def on_skip(self):
        self.parent.handle_check_board_skipped(self.check)

    @override
    def on_complete(self):
        self.parent.handle_check_board_complete(self.check)
