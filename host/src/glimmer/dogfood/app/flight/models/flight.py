# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.statemachine import InvalidStateError, StateEnum
from glimmer.dogfood.app import job

from .board import Board, BoardOutcome, BoardState
from .last_action import LastAction, LastActionType
from .next_action import NextAction, NextActionBuilder, NextActionType
from .placement import FailedReason, Placement, PlacementState


class State(StateEnum):
    NOT_STARTED = enum.auto()
    IN_PROGRESS = enum.auto()
    DONE = enum.auto()


class Outcome(StateEnum):
    CANCELLED = enum.auto()
    PARTIALLY_COMPLETED = enum.auto()
    COMPLETED = enum.auto()


@dataclass(kw_only=True, slots=True, repr=False)
class Flight:
    job: Final[job.Job]
    boards: dict[str, Board] = field(default_factory=dict, repr=False)

    state: State = field(init=False, default=State.NOT_STARTED)
    last_action: LastAction | None = field(init=False, default=None)

    outcome: Outcome | None = field(init=False, default=None)

    def __post_init__(self):
        for job_board in self.job.enabled_boards:
            Board(flight=self, job=job_board)

    @property
    def current_board(self) -> Board | None:
        if self.state != State.IN_PROGRESS:
            return None

        # NOTE: Like board.current_placement, we must be careful here because a previously completed board may be
        # reset while a later board is in progress.
        #
        # Consider the following boards:
        # - B0: is "done"
        # - B1: is "not started" (was reset after being completed)
        # - B2: is "in progress"
        # - B3: is "not started"
        #
        # In this case, we should return B2 as the current board, since it's the one that's actively being worked on,
        # even though B1 is the first non-done board.

        # Find the first *in progress* board first, since that's the one we want to return if it exists.
        for board in self.boards.values():
            if board.state == BoardState.IN_PROGRESS:
                return board

        # Otherwise, try to return the first not done board
        for board in self.boards.values():
            if board.state != BoardState.DONE:
                return board

        return None

    @property
    def expect_current_board(self) -> Board:
        if not (board := self.current_board):
            msg = "expected current board to be non-none"
            raise InvalidStateError(msg)
        return board

    @property
    def current_placement(self) -> Placement | None:
        board = self.current_board
        if board is None:
            return None

        return board.current_placement

    @property
    def expect_current_placement(self) -> Placement:
        if not (placement := self.current_placement):
            msg = "expected current placement to be non-none"
            raise InvalidStateError(msg)
        return placement

    @property
    def is_done(self) -> bool:
        return self.state == State.DONE

    @property
    def is_all_boards_done(self) -> bool:
        return all(board.is_done for board in self.boards.values())

    @property
    def is_finishable(self) -> bool:
        return self.state == State.IN_PROGRESS and self.is_all_boards_done

    @property
    def next_action(self) -> NextAction:
        builder = NextActionBuilder()

        match self.state:
            case State.NOT_STARTED:
                return builder(NextActionType.START_FLIGHT)
            case State.DONE:
                return builder(NextActionType.NONE)
            # NOTE: The order here is important!
            case _ if self.is_finishable:
                return builder(NextActionType.FINISH_FLIGHT)
            case State.IN_PROGRESS:
                pass

        board = builder.board = self.current_board
        if not board:
            return builder.invalid("flight in progress, but no current board")

        match board.state:
            case BoardState.NOT_STARTED:
                return builder(NextActionType.START_BOARD)
            case BoardState.DONE:
                # NOTE: This state isn't typically encountered, but handled gracefully here.
                return builder(NextActionType.NEXT_BOARD)
            case _ if board.is_finishable:
                return builder(NextActionType.FINISH_BOARD)
            case BoardState.IN_PROGRESS:
                pass

        placement = builder.placement = self.current_placement
        if not placement:
            return builder.invalid("board in progress, but no current placement")

        if placement.takeover_state:
            return builder(NextActionType.TAKEOVER)

        match placement.state:
            case PlacementState.NOT_STARTED:
                return builder(NextActionType.START_PLACEMENT)
            case PlacementState.STARTED:
                return builder(NextActionType.FEED)
            case PlacementState.FEEDING as state:
                return builder.transient(state)
            case PlacementState.FED:
                return builder(NextActionType.PICK)
            case PlacementState.FEED_FAILED:
                return builder.fail(FailedReason.FEED)
            case PlacementState.PICKING as state:
                return builder.transient(state)
            case PlacementState.PICKED:
                return builder(NextActionType.ALIGN)
            case PlacementState.PICK_FAILED:
                return builder.fail(FailedReason.PICK)
            case PlacementState.ALIGNING as state:
                return builder.transient(state)
            case PlacementState.ALIGNED:
                return builder(NextActionType.PLACE)
            case PlacementState.ALIGN_FAILED:
                return builder.fail(FailedReason.ALIGN)
            case PlacementState.PLACING as state:
                return builder.transient(state)
            case PlacementState.PLACED:
                return builder(NextActionType.FINISH_PLACEMENT)
            case PlacementState.DISCARDING as state:
                return builder.transient(state)
            case PlacementState.DISCARDED:
                return builder.fail(FailedReason.OPERATOR)
            case PlacementState.DONE:
                # NOTE: This state isn't typically encountered, but handled gracefully here.
                return builder(NextActionType.NEXT_PLACEMENT)

        return builder.invalid("unexpected flight/board/placement state combination")

    def start(self):
        self.state = self.state.transition(State.NOT_STARTED, State.IN_PROGRESS)
        self.last_action = LastAction(type=LastActionType.STARTED_FLIGHT)

    def cancel(self) -> bool:
        if self.is_done:
            return False

        self.state = State.DONE
        self.outcome = Outcome.CANCELLED
        self.last_action = LastAction(type=LastActionType.CANCELLED_FLIGHT)

        for board in self.boards.values():
            board.try_cancel_or_skip()

        return True

    def finish(self):
        self.state = self.state.transition(
            State.IN_PROGRESS,
            State.DONE,
            (self.is_all_boards_done, "all boards must be done to finish flight"),
        )

        self.outcome = (
            Outcome.COMPLETED
            if all(board.outcome == BoardOutcome.COMPLETED for board in self.boards.values())
            else Outcome.PARTIALLY_COMPLETED
        )
        self.last_action = LastAction(type=LastActionType.FINISHED_FLIGHT)

    # TODO: This could be eliminated with a "domain service"
    def handle_board_or_placement_reset(self):
        # If any previously completed board or placement was reset, move back to the in-progress state.
        if self.state != State.DONE:
            return

        if all(board.is_done for board in self.boards.values()):
            return

        self.state = State.IN_PROGRESS
        self.outcome = None
