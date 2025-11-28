# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Protocol

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.preflight.types import Boards, ConfirmedBoard, ConfirmedBoards, PendingBoards

from .check_board import CheckBoard


class IProvider(CheckBoard.IProvider, Protocol):
    pass


class IRepository(Protocol):
    def save_confirmed_boards(self, boards: ConfirmedBoards): ...


class State(StateEnum):
    INITIAL = enum.auto()
    CHECKING = enum.auto()
    SKIPPED = enum.auto()
    COMPLETED = enum.auto()


@dataclass(kw_only=True)
class CheckBoards(ChangeNotifier):
    State = State

    provider: IProvider = field(repr=False)
    repository: IRepository | None = field(default=None, repr=False)
    required: bool = True

    initial: Boards = field(repr=False)

    state: State = field(default=State.INITIAL, init=False)
    pending: PendingBoards = field(init=False, repr=False)
    confirmed: ConfirmedBoards | None = field(default=None, init=False, repr=False)

    checks: Mapping[str, CheckBoard] = field(default_factory=dict, init=False, repr=False)

    def __post_init__(self):
        self.required = self.initial.has_pose_for_all_boards
        self.pending = self.initial.as_pending()

    @property
    def completed(self) -> bool:
        return self.state in (State.COMPLETED, State.SKIPPED)

    @property
    def skipped(self) -> bool:
        return self.state == State.SKIPPED

    @notify_listeners
    def skip(self):
        self.state = self.state.transition(
            State.INITIAL,
            State.SKIPPED,
            (self.required is False, "required"),
        )
        self._finish()

    @property
    def checking(self) -> bool:
        return self.state == State.CHECKING

    def start(self):
        self.state = self.state.transition(State.INITIAL, State.CHECKING)
        self.checks = {
            board.name: CheckBoard(
                provider=self.provider,
                repository=self,
                initial=board,
            )
            for board in self.initial.boards.values()
        }

    @property
    def current_check_board_step(self) -> CheckBoard | None:
        for board in self.checks.values():
            if not board.completed:
                return board

        return None

    @notify_listeners
    def save_confirmed_board(self, board: ConfirmedBoard):
        self.state.assert_in(State.CHECKING)

        self.pending = self.pending.add_confirmed_board(board)

        if self.pending.has_confirmed_all_boards:
            self.state = self.state.transition(State.CHECKING, State.COMPLETED)
            self._finish()

    def _finish(self):
        self.confirmed = self.pending.as_confirmed()
        if self.repository is not None:
            self.repository.save_confirmed_boards(self.confirmed)
