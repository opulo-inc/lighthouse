# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Protocol, override

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.dogfood.framework import StateEnum

from .check_board import Board, CheckBoard


class IProvider(CheckBoard.IProvider, Protocol):
    def must_check_boards(self) -> bool: ...
    def get_boards(self) -> Mapping[str, Board]: ...


class State(StateEnum):
    INITIAL = enum.auto()
    CHECKING = enum.auto()
    SKIPPED = enum.auto()
    COMPLETED = enum.auto()


@dataclass
class CheckBoards(ChangeNotifier):
    State = State
    provider: IProvider

    state: State = field(init=False, default=State.INITIAL)
    boards: Mapping[str, Board] = field(init=False, default_factory=dict)
    confirmed_boards: dict[str, Board] = field(init=False, default_factory=dict)

    check_board_steps: Mapping[str, CheckBoard] = field(init=False, default_factory=dict)

    def __post_init__(self):
        self.boards = self.provider.get_boards()

    @property
    def required(self) -> bool:
        return self.provider.must_check_boards()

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

    @property
    def checking(self) -> bool:
        return self.state == State.CHECKING

    def start(self):
        provider = _CheckBoardProvider(host=self)

        self.state = self.state.transition(State.INITIAL, State.CHECKING)
        self.boards = self.provider.get_boards()
        self.check_board_steps = {
            board.name: CheckBoard(
                provider=provider,
                initial=board,
            )
            for board in self.boards.values()
        }

    @property
    def current_check_board_step(self) -> CheckBoard | None:
        for board in self.check_board_steps.values():
            if not board.completed:
                return board

        return None

    @notify_listeners
    def confirm_board(self, board: Board):
        self.state.assert_in(State.CHECKING)

        assert board.measured_pose, "confirmed board must have measured pose"

        self.provider.confirm_board(board)

        self.confirmed_boards[board.name] = board

        if self.all_boards_confirmed:
            self.state = self.state.transition(State.CHECKING, State.COMPLETED)

    @property
    def all_boards_confirmed(self) -> bool:
        return set(self.boards.keys()) == set(self.confirmed_boards.keys())


@dataclass(kw_only=True, frozen=True, slots=True)
class _CheckBoardProvider(CheckBoard.IProvider):
    host: CheckBoards

    @override
    def confirm_board(self, board: Board):
        return self.host.confirm_board(board)

    @override
    def calculate_board_pose(self, board: Board, fiducial_measurements):
        return self.host.provider.calculate_board_pose(board, fiducial_measurements)

    @override
    def create_fiducial_xy_robot(self):
        return self.host.provider.create_fiducial_xy_robot()

    @override
    def measure_board_fiducial(self, starting_position, options):
        return self.host.provider.measure_board_fiducial(starting_position, options)
