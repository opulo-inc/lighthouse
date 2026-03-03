# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass
from typing import Final, override

from glimmer.common.statemachine import StateEnum
from glimmer.common.string_case import to_sentence_case


class LastActionType(StateEnum):
    STARTED_FLIGHT = enum.auto()

    STARTED_BOARD = enum.auto()

    STARTED_PLACEMENT = enum.auto()

    TOOKOVER = enum.auto()
    ABANDONED = enum.auto()

    FED = enum.auto()
    PICKED = enum.auto()
    ALIGNED = enum.auto()
    PLACED = enum.auto()
    DISCARDED = enum.auto()

    FAILED_PLACEMENT = enum.auto()
    CANCELLED_PLACEMENT = enum.auto()
    SKIPPED_PLACEMENT = enum.auto()
    FINISHED_PLACEMENT = enum.auto()
    RESET_PLACEMENT = enum.auto()

    FINISHED_BOARD = enum.auto()
    CANCELLED_BOARD = enum.auto()
    SKIPPED_BOARD = enum.auto()
    RESET_BOARD = enum.auto()

    FINISHED_FLIGHT = enum.auto()
    CANCELLED_FLIGHT = enum.auto()

    FLIGHT_DONE = enum.auto()


@dataclass(slots=True, frozen=True)
class LastAction:
    """Last action describes the most recent action that flight took, either autonomously or through operator
    intervention.

    In contrast to `NextAction`, this is log/record of what has actually happened and explicitly includes operator-
    initiated actions like "cancelled placement" or "skipped board".
    """

    Type = LastActionType

    type: Final[LastActionType]
    board: Final[str | None] = None
    placement: Final[str | None] = None

    @property
    def description(self):
        if (p := self.placement) is not None:
            item = f"{self.board} : {p}"
        elif (b := self.board) is not None:
            item = f"{b}"
        else:
            item = None

        action = to_sentence_case(self.type.name)

        return " ".join(filter(None, (action, item)))

    @override
    def __eq__(self, value: object | LastActionComparable) -> bool:
        match value:
            case LastAction():
                return self.type == value.type and self.board == value.board and self.placement == value.placement
            case LastActionType():
                return self.type == value
            case (LastActionType() as action, str() as board_name):
                return self.type == action and self.board == board_name
            case (LastActionType() as action, str() as board_name, str() as placement_name):
                return self.type == action and self.board == board_name and self.placement == placement_name
            case _:
                raise NotImplementedError()

    @override
    def __hash__(self) -> int:
        return hash((self.type, self.board, self.placement))


type LastActionComparable = LastAction | LastActionType | tuple[LastActionType, str] | tuple[LastActionType, str, str]
