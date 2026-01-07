# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.events import Emitter
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood2.app.job.models import Board
from glimmer.dogfood2.app.preflight.check_board import CheckBoard
from glimmer.dogfood2.app.preflight.common.check_model import BaseCheckModel


class State(StateEnum):
    INITIAL = enum.auto()
    """Step hasn't started"""

    CHECKING_BOARDS = enum.auto()
    """An individual board is being checked"""

    READY = enum.auto()
    """All boards have been checked and are ready for operator confirmation, or the boards were previously checked"""

    DONE = enum.auto()


@dataclass(kw_only=True)
class CheckBoards(BaseCheckModel):
    boards: Sequence[Board] = field(default_factory=list)

    state: State = field(init=False, default=State.INITIAL)
    check_boards: Sequence[CheckBoard] = field(init=False)
    is_optional: bool = field(init=False, default=False)

    on_check_board_complete: Final[Emitter[CheckBoard]] = field(init=False, default_factory=Emitter)

    def __post_init__(self):
        self.check_boards = [CheckBoard(board=board) for board in self.boards]
        for check in self.check_boards:
            check.on_done.add_listener(self.handle_check_board_done)

        if self.is_ready_for_flight:
            self.state = State.READY
            self.is_optional = True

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
        self.notify_started()

    def handle_check_board_done(self, check: CheckBoard):
        if check.was_cancelled:
            self.cancel()
            return

        if check.was_completed:
            self.on_check_board_complete.fire(check)

        if self.state == State.CHECKING_BOARDS and self.is_all_checks_done:
            self.finish_checking_board()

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
        self.notify_completed()

    def skip(self):
        self.state = self.state.transition(
            State.READY,
            State.DONE,
            (self.is_optional, "must be optional"),
        )
        self.notify_skipped()

        self.was_skipped = True
