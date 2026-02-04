# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass
from typing import Final

from glimmer.common.statemachine import StateEnum
from glimmer.common.string_case import to_sentence_case

from .board import Board
from .placement import FailedReason, Placement, PlacementState


class NextActionType(StateEnum):
    NONE = enum.auto()

    INVALID = enum.auto()
    """The system is in an invalid state and cannot continue."""

    OPERATOR = enum.auto()
    """The operator has taken over; operator must explicitly confirm or abandon to continue."""
    TRANSIENT = enum.auto()
    """In the middle of an operator (picking, feeding, etc.), wait for completion."""

    START_FLIGHT = enum.auto()
    START_BOARD = enum.auto()
    START_PLACEMENT = enum.auto()

    FEED = enum.auto()
    PICK = enum.auto()
    ALIGN = enum.auto()
    PLACE = enum.auto()

    # NOTE: Autonomous never directly performs discard, only indirectly through abandon or fail states
    # DISCARD = enum.auto()
    # TODO: Replace with generic abandon? should fail be distinct?
    FAIL = enum.auto()

    FINISH_PLACEMENT = enum.auto()
    NEXT_PLACEMENT = enum.auto()
    FINISH_BOARD = enum.auto()
    NEXT_BOARD = enum.auto()
    FINISH_FLIGHT = enum.auto()


@dataclass(slots=True, frozen=True)
class NextAction:
    Type = NextActionType

    type: Final[NextActionType]
    board: Final[str | None] = None
    placement: Final[str | None] = None
    failed_reason: FailedReason | None = None
    invalid_reason: str | None = None
    transient_state: PlacementState | None = None

    @property
    def description(self) -> str:
        if (p := self.placement) is not None:
            item = f"{self.board} : {p}"
        elif (b := self.board) is not None:
            item = f"{b}"
        else:
            item = None

        action = to_sentence_case(self.type.name)
        transient_state = to_sentence_case(self.transient_state or "unknown transient state")
        invalid_reason = f"({to_sentence_case(self.invalid_reason or 'unknown')})"
        failed_reason = f"({to_sentence_case(self.failed_reason or 'unknown')})"

        match self.type:
            case NextActionType.OPERATOR:
                parts = ("awaiting operator action",)
            case NextActionType.TRANSIENT:
                parts = (transient_state, item, "...")
            case NextActionType.INVALID:
                parts = (action, item, invalid_reason, "!")
            case NextActionType.FAIL:
                parts = (action, item, failed_reason)
            case NextActionType.NEXT_PLACEMENT | NextActionType.NEXT_BOARD:
                parts = (action, "after", item)
            case _:
                parts = (action, item)

        return " ".join(filter(None, parts))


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
        invalid_reason: str | None = None,
        transient_state: PlacementState | None = None,
    ) -> NextAction:
        return NextAction(
            type=action,
            board=self.board.name if self.board is not None else None,
            placement=self.placement.name if self.placement is not None else None,
            failed_reason=failed_reason,
            invalid_reason=invalid_reason,
            transient_state=transient_state,
        )
