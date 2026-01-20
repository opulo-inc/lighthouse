# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass
from typing import Final

from glimmer.common.statemachine import StateEnum
from glimmer.common.string_case import to_sentence_case

from .models import Board, BoardState, FailedReason, Flight, Placement, PlacementState, State


class Action(StateEnum):
    NONE = enum.auto()
    TRANSIENT = enum.auto()
    INVALID = enum.auto()

    START_FLIGHT = enum.auto()
    START_BOARD = enum.auto()
    START_PLACEMENT = enum.auto()

    FEED = enum.auto()
    PICK = enum.auto()
    ALIGN = enum.auto()
    PLACE = enum.auto()
    # NOTE: Autonomous never directly performs discard, only indirectly through FAIL.
    # DISCARD = enum.auto()
    FAIL = enum.auto()

    FINISH_PLACEMENT = enum.auto()
    NEXT_PLACEMENT = enum.auto()
    FINISH_BOARD = enum.auto()
    NEXT_BOARD = enum.auto()
    FINISH_FLIGHT = enum.auto()


@dataclass(slots=True, frozen=True)
class Result:
    action: Final[Action]
    board: Final[Board | None] = None
    placement: Final[Placement | None] = None
    failed_reason: FailedReason | None = None
    invalid_reason: str | None = None
    transient_state: PlacementState | None = None

    @property
    def description(self) -> str:
        if (p := self.placement) is not None:
            item = f"{p.job.board.name} : {p.job.name}"
        elif (b := self.board) is not None:
            item = f"{b.job.name}"
        else:
            item = "no board or placement"

        match self.action:
            case Action.NONE:
                return "None"
            case Action.TRANSIENT:
                state = to_sentence_case(self.transient_state or "unknown transient state")
                return f"{state} {item}..."
            case Action.INVALID:
                reason = self.invalid_reason or "unspecified reason"
                return f"Unknown, invalid state ({reason})"

            case Action.START_FLIGHT:
                return "Start flight"
            case Action.START_BOARD | Action.START_PLACEMENT:
                return f"Start {item}"
            case Action.FEED:
                return f"Feed {item}"
            case Action.PICK:
                return f"Pick {item}"
            case Action.ALIGN:
                return f"Align {item}"
            case Action.PLACE:
                return f"Place {item}"
            case Action.FAIL:
                reason = to_sentence_case(self.failed_reason or "unspecified reason")
                return f"Fail {item} ({reason})"
            case Action.FINISH_PLACEMENT | Action.NEXT_PLACEMENT | Action.FINISH_BOARD | Action.NEXT_BOARD:
                return f"Finish {item}"
            case Action.FINISH_FLIGHT:
                return "Finish flight"


@dataclass(slots=True)
class _ResultBuilder:
    board: Board | None = None
    placement: Placement | None = None

    def invalid(self, reason: str | None = None) -> Result:
        return self(
            action=Action.INVALID,
            invalid_reason=reason,
        )

    def fail(self, reason: FailedReason) -> Result:
        return self(
            Action.FAIL,
            failed_reason=reason,
        )

    def transient(self, state: PlacementState) -> Result:
        return self(
            Action.TRANSIENT,
            transient_state=state,
        )

    def __call__(
        self,
        action: Action,
        failed_reason: FailedReason | None = None,
        invalid_reason: str | None = None,
        transient_state: PlacementState | None = None,
    ) -> Result:
        return Result(
            action=action,
            board=self.board,
            placement=self.placement,
            failed_reason=failed_reason,
            invalid_reason=invalid_reason,
            transient_state=transient_state,
        )


def next_action(flight: Flight) -> Result:
    builder = _ResultBuilder()

    match flight.state:
        case State.NOT_STARTED:
            return builder(Action.START_FLIGHT)
        case State.DONE:
            return builder(Action.NONE)
        # NOTE: The order here is important!
        case _ if flight.is_finishable:
            return builder(Action.FINISH_FLIGHT)
        case State.IN_PROGRESS:
            pass

    board = builder.board = flight.current_board
    if not board:
        return builder.invalid("flight in progress, but no current board")

    match board.state:
        case BoardState.NOT_STARTED:
            return builder(Action.START_BOARD)
        case BoardState.DONE:
            # NOTE: This state isn't typically encountered, but handled gracefully here.
            return builder(Action.NEXT_BOARD)
        case _ if board.is_finishable:
            return builder(Action.FINISH_BOARD)
        case BoardState.IN_PROGRESS:
            pass

    placement = builder.placement = flight.current_placement
    if not placement:
        return builder.invalid("board in progress, but no current placement")

    match placement.state:
        case PlacementState.NOT_STARTED:
            return builder(Action.START_PLACEMENT)
        case PlacementState.STARTED:
            return builder(Action.FEED)
        case PlacementState.FEEDING as state:
            return builder.transient(state)
        case PlacementState.FED:
            return builder(Action.PICK)
        case PlacementState.FEED_FAILED:
            return builder.fail(FailedReason.FEED)
        case PlacementState.PICKING as state:
            return builder.transient(state)
        case PlacementState.PICKED:
            return builder(Action.ALIGN)
        case PlacementState.PICK_FAILED:
            return builder.fail(FailedReason.PICK)
        case PlacementState.ALIGNING as state:
            return builder.transient(state)
        case PlacementState.ALIGNED:
            return builder(Action.PLACE)
        case PlacementState.ALIGN_FAILED:
            return builder.fail(FailedReason.ALIGN)
        case PlacementState.ALIGN_REVIEW:
            return builder(Action.PLACE)
        case PlacementState.PLACING as state:
            return builder.transient(state)
        case PlacementState.PLACED:
            return builder(Action.FINISH_PLACEMENT)
        case PlacementState.DISCARDING as state:
            return builder.transient(state)
        case PlacementState.DISCARDED:
            return builder.fail(FailedReason.OPERATOR)
        case PlacementState.DONE:
            # NOTE: This state isn't typically encountered, but handled gracefully here.
            return builder(Action.NEXT_PLACEMENT)

    return builder.invalid("unexpected flight/board/placement state combination")
