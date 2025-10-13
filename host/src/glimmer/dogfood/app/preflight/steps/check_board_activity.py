# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.dogfood.app.preflight.types import Board, PendingBoard, PosedBoard
from glimmer.dogfood.framework import IActivity, action

from .base_step_activity import BaseStepActivity, WithChild, WithSkip
from .check_board import CheckBoard
from .check_board_fiducial_activity import CheckBoardFiducialActivity


@dataclass(kw_only=True, frozen=True, slots=True)
class State:
    state: CheckBoard.State
    initial: Board
    pending: PendingBoard
    posed: PosedBoard | None

    @classmethod
    def create(cls, model: CheckBoard) -> State:
        return cls(
            state=model.state,
            initial=model.initial,
            pending=model.pending,
            posed=model.posed,
        )


@dataclass(kw_only=True)
class CheckBoardActivity(WithSkip, WithChild, BaseStepActivity):
    State = State
    check_board: CheckBoard

    @property
    @override
    def state(self):
        return State.create(self.check_board)

    @override
    def on_start(self):
        if self.check_board.required:
            self.run_action(self.start)

    @override
    def on_resume(self):
        if self.was_child_cancelled:
            return

        if self.check_board.checking:
            self.maybe_start_child(self._next_step_activity())

    @override
    def on_skip(self):
        self.check_board.skip()

    @action
    def start(self):
        self.check_board.start()
        self.maybe_start_child(self._next_step_activity())

    @action
    def confirm(self):
        self.check_board.confirm()
        self.complete_activity()

    def _next_step_activity(self) -> IActivity | None:
        check_fiducial = self.check_board.current_check_fiducial_step

        if check_fiducial is None:
            return None

        return CheckBoardFiducialActivity(check_board=self.check_board, check_fiducial=check_fiducial)
