# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import override

from glimmer.dogfood.app.preflight.types import Board
from glimmer.dogfood.framework import IActivity, action

from .base_step_activity import BaseStepActivity, WithChild, WithSkip
from .check_board_activity import CheckBoardActivity
from .check_boards import CheckBoards


@dataclass(kw_only=True, frozen=True, slots=True)
class State:
    state: CheckBoards.State
    boards: Mapping[str, Board]

    @classmethod
    def create(cls, model: CheckBoards) -> State:
        return cls(
            state=model.state,
            boards=model.initial.boards,
        )


@dataclass(kw_only=True)
class CheckBoardsActivity(WithSkip, WithChild, BaseStepActivity):
    check_boards: CheckBoards

    @property
    @override
    def state(self):
        return State.create(self.check_boards)

    @override
    def on_start(self):
        if self.check_boards.required:
            self.run_action_next(self.start)

    @override
    def on_resume(self) -> None:
        if self.propagate_cancel():
            return

        if self.check_boards.completed:
            self.complete_activity()
            return

        if self.check_boards.checking:
            self.maybe_start_child(self._next_step_activity())

    @override
    def on_skip(self):
        self.check_boards.skip()

    @action
    def start(self):
        self.check_boards.start()
        self.maybe_start_child(self._next_step_activity())

    def _next_step_activity(self) -> IActivity | None:
        check_board = self.check_boards.current_check_board_step

        if check_board is None:
            return None

        return CheckBoardActivity(check_board=check_board)
