# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass
from typing import Final, override

from glimmer.common.statemachine import StateEnum
from glimmer.common.string_case import to_sentence_case

from .board import Board
from .placement import FailedReason, Placement, PlacementState


class NextActionType(StateEnum):
    NONE = enum.auto()

    INVALID = enum.auto()
    """The system is in an invalid state and cannot continue."""

    TRANSIENT = enum.auto()
    """In the middle of an operation (picking, feeding, etc.), wait for completion."""

    TAKEOVER = enum.auto()
    """The operator has taken over; operator must explicitly confirm or abandon to continue."""

    START_FLIGHT = enum.auto()
    START_BOARD = enum.auto()
    START_PLACEMENT = enum.auto()

    FEED = enum.auto()
    PICK = enum.auto()
    ALIGN = enum.auto()
    PLACE = enum.auto()

    FAIL = enum.auto()

    FINISH_PLACEMENT = enum.auto()
    NEXT_PLACEMENT = enum.auto()
    FINISH_BOARD = enum.auto()
    NEXT_BOARD = enum.auto()
    FINISH_FLIGHT = enum.auto()


@dataclass(slots=True, frozen=True)
class NextAction:
    """Next action describes the next expected action that flight will take *autonomously* based on its current state.

    This action is taken either when the operator clicks "advance" or when the flight's autonomous worker is running.

    This is used in a few places:
    - By the UI to inform the operator of what to expect next.
    - By tests to assert on expected state transitions.
    - By the flight service to actually carry out the action during `advance()`.
    """

    type: Final[NextActionType]
    board: Final[str | None] = None
    placement: Final[str | None] = None
    failed_reason: FailedReason | None = None
    transient_state: PlacementState | None = None
    invalid_reason: str | None = None

    @property
    def description(self) -> str:
        if (p := self.placement) is not None:
            item = f"{self.board} : {p}"
        elif (b := self.board) is not None:
            item = f"{b}"
        else:
            item = None

        action = to_sentence_case(self.type.name)

        match self.type:
            case NextActionType.TAKEOVER:
                return "Awaiting operator action"
            case NextActionType.TRANSIENT:
                transient_state = to_sentence_case(self.transient_state or "unknown transient state")
                return f"{transient_state} {item} ..."
            case NextActionType.INVALID:
                invalid_reason = f"({to_sentence_case(self.invalid_reason or 'unknown')})"
                return f"{action} {item} {invalid_reason}!"
            case NextActionType.FAIL:
                failed_reason = f"({to_sentence_case(self.failed_reason or 'unknown')})"
                return f"Mark {item} as failed {failed_reason}"
            case NextActionType.NEXT_PLACEMENT | NextActionType.NEXT_BOARD:
                parts = (action, "after", item)
            case _:
                parts = (action, item)

        return " ".join(filter(None, parts))

    @override
    def __eq__(self, value: object | NextActionComparable) -> bool:
        match value:
            case NextAction():
                return self.type == value.type and self.board == value.board and self.placement == value.placement
            case NextActionType():
                return self.type == value
            case (NextActionType() as action, str() as board_name):
                return self.type == action and self.board == board_name
            case (NextActionType() as action, str() as board_name, str() as placement_name):
                return self.type == action and self.board == board_name and self.placement == placement_name
            case _:
                raise NotImplementedError()

    @override
    def __hash__(self) -> int:
        return hash(
            (
                self.type,
                self.board,
                self.placement,
                self.failed_reason,
                self.invalid_reason,
                self.transient_state,
            )
        )


type NextActionComparable = NextAction | NextActionType | tuple[NextActionType, str] | tuple[NextActionType, str, str]


@dataclass(slots=True)
class NextActionBuilder:
    board: Board | None = None
    placement: Placement | None = None

    def invalid(self, reason: str | None = None) -> NextAction:
        return self(
            action=NextActionType.INVALID,
            invalid_reason=reason,
        )

    def fail(self, reason: FailedReason) -> NextAction:
        return self(
            NextActionType.FAIL,
            failed_reason=reason,
        )

    def transient(self, state: PlacementState) -> NextAction:
        return self(
            NextActionType.TRANSIENT,
            transient_state=state,
        )

    def __call__(
        self,
        action: NextActionType,
        failed_reason: FailedReason | None = None,
        transient_state: PlacementState | None = None,
        invalid_reason: str | None = None,
    ) -> NextAction:
        return NextAction(
            type=action,
            board=self.board.name if self.board is not None else None,
            placement=self.placement.name if self.placement is not None else None,
            failed_reason=failed_reason,
            invalid_reason=invalid_reason,
            transient_state=transient_state,
        )
