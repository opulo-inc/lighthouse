# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, override

from glimmer.common.statemachine import StateEnum
from glimmer.common.string_case import to_sentence_case

if TYPE_CHECKING:
    from .board import Board
    from .placement import Placement


class LastActionType(StateEnum):
    STARTED_FLIGHT = enum.auto()
    STARTED_BOARD = enum.auto()
    STARTED_PLACEMENT = enum.auto()
    FED_PLACEMENT = enum.auto()
    PICKED_PLACEMENT = enum.auto()
    ALIGNED_PLACEMENT = enum.auto()
    PLACED_PLACEMENT = enum.auto()
    DISCARDED_PLACEMENT = enum.auto()
    FAILED_PLACEMENT = enum.auto()
    CANCELLED_PLACEMENT = enum.auto()
    FINISHED_PLACEMENT = enum.auto()
    FINISHED_BOARD = enum.auto()
    CANCELLED_BOARD = enum.auto()
    FINISHED_FLIGHT = enum.auto()
    CANCELLED_FLIGHT = enum.auto()
    PLACEMENT_DONE = enum.auto()
    BOARD_DONE = enum.auto()
    FLIGHT_DONE = enum.auto()


@dataclass(slots=True, frozen=True)
class LastAction:
    Type = LastActionType

    type: Final[LastActionType]
    board: Final[Board | None] = None
    placement: Final[Placement | None] = None

    @property
    def description(self):
        if (p := self.placement) is not None:
            item = f"{p.job.board.name} : {p.job.name}"
        elif (b := self.board) is not None:
            item = f"{b.job.name}"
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
                return self.type == action and self.board is not None and self.board.job.name == board_name
            case (LastActionType() as action, str() as board_name, str() as placement_name):
                return (
                    self.type == action
                    and self.placement is not None
                    and self.placement.board.job.name == board_name
                    and self.placement.job.name == placement_name
                )
            case (LastActionType() as action, maybe_board):
                return self.type == action and self.board == maybe_board
            case (LastActionType() as action, maybe_placement):
                return self.type == action and self.placement == maybe_placement
            case _:
                raise NotImplementedError()

    @override
    def __hash__(self) -> int:
        return hash((self.type, self.board, self.placement))


type LastActionComparable = (
    LastAction | LastActionType | tuple[LastActionType, Board | Placement | str] | tuple[LastActionType, str, str]
)
