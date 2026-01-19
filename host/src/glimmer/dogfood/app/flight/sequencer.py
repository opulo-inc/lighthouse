# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass
from typing import Final

from glimmer.common.statemachine import StateEnum
from glimmer.common.string_case import to_sentence_case

from .models import Board, BoardState, CancelReason, Flight, Placement, PlacementState, State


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
    DISCARD = enum.auto()

    CANCEL_PLACEMENT = enum.auto()

    COMPLETE_PLACEMENT = enum.auto()
    NEXT_PLACEMENT = enum.auto()
    COMPLETE_BOARD = enum.auto()
    NEXT_BOARD = enum.auto()
    COMPLETE_FLIGHT = enum.auto()


@dataclass(slots=True, frozen=True)
class Result:
    action: Final[Action]
    board: Final[Board | None] = None
    placement: Final[Placement | None] = None
    cancel_reason: CancelReason | None = None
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
            case Action.DISCARD:
                return f"Discard {item}"
            case Action.CANCEL_PLACEMENT:
                reason = to_sentence_case(self.cancel_reason or "unspecified reason")
                return f"Cancel {item} ({reason})"
            case Action.COMPLETE_PLACEMENT | Action.NEXT_PLACEMENT | Action.COMPLETE_BOARD | Action.NEXT_BOARD:
                return f"Finish {item}"
            case Action.COMPLETE_FLIGHT:
                return "Complete flight"


@dataclass(slots=True)
class _ResultBuilder:
    board: Board | None = None
    placement: Placement | None = None

    def invalid(self, reason: str | None = None) -> Result:
        return self(
            action=Action.INVALID,
            invalid_reason=reason,
        )

    def cancel_placement(self, reason: CancelReason) -> Result:
        return self(
            Action.CANCEL_PLACEMENT,
            cancel_reason=reason,
        )

    def transient(self, state: PlacementState) -> Result:
        return self(
            Action.TRANSIENT,
            transient_state=state,
        )

    def __call__(
        self,
        action: Action,
        cancel_reason: CancelReason | None = None,
        invalid_reason: str | None = None,
        transient_state: PlacementState | None = None,
    ) -> Result:
        return Result(
            action=action,
            board=self.board,
            placement=self.placement,
            cancel_reason=cancel_reason,
            invalid_reason=invalid_reason,
            transient_state=transient_state,
        )


def next_action(flight: Flight) -> Result:
    builder = _ResultBuilder()

    match flight.state:
        case State.NOT_STARTED:
            return builder(Action.START_FLIGHT)
        case State.IN_PROGRESS if flight.is_all_boards_done:
            return builder(Action.COMPLETE_FLIGHT)
        case State.COMPLETED | State.CANCELLED:
            return builder(Action.NONE)
        case State.IN_PROGRESS:
            pass

    board = builder.board = flight.current_board
    if not board:
        return builder.invalid("flight in progress, but no current board")

    match board.state:
        case BoardState.NOT_STARTED:
            return builder(Action.START_BOARD)
        case BoardState.COMPLETED | BoardState.CANCELLED:
            # NOTE: These states aren't typically encountered, but handled gracefully here.
            return builder(Action.NEXT_BOARD)
        case BoardState.IN_PROGRESS if board.is_all_placements_done:
            return builder(Action.COMPLETE_BOARD)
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
            return builder.cancel_placement(CancelReason.FEED_FAILED)
        case PlacementState.PICKING as state:
            return builder.transient(state)
        case PlacementState.PICKED:
            return builder(Action.ALIGN)
        case PlacementState.PICK_FAILED:
            return builder.cancel_placement(CancelReason.PICK_FAILED)
        case PlacementState.ALIGNING as state:
            return builder.transient(state)
        case PlacementState.ALIGNED:
            return builder(Action.PLACE)
        case PlacementState.ALIGN_FAILED:
            return builder.cancel_placement(CancelReason.ALIGN_FAILED)
        case PlacementState.PLACING as state:
            return builder.transient(state)
        case PlacementState.PLACED:
            return builder(Action.COMPLETE_PLACEMENT)
        case PlacementState.DISCARDING as state:
            return builder.transient(state)
        case PlacementState.DISCARDED:
            return Result(
                Action.CANCEL_PLACEMENT,
                board,
                placement,
                cancel_reason=placement.discard_reason,
            )
        case PlacementState.COMPLETED | PlacementState.CANCELLED:
            # NOTE: These states aren't typically encountered, but handled gracefully here.
            return builder(Action.NEXT_PLACEMENT)

    return builder.invalid("unexpected flight/board/placement state combination")
