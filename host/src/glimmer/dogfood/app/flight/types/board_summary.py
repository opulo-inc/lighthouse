# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal, cast

from glimmer.common.geometry import Angle, Vec2

from .board import Board
from .placement_summary import PlacementSummary

type BoardStateName = Literal[
    "not_started",
    "in_progress",
    "completed",
    "cancelled",
]


@dataclass(kw_only=True, frozen=True, slots=True)
class BoardSummary:
    state: BoardStateName
    name: str
    world_xyr: tuple[Vec2, Angle]
    placements: Mapping[str, PlacementSummary]

    @classmethod
    def create(cls, board: Board) -> BoardSummary:
        return cls(
            state=cast(BoardStateName, board.state.value),
            name=board.name,
            # TODO: Add world position to summary
            world_xyr=(Vec2(0, 0), Angle(degrees=0)),
            placements={name: PlacementSummary.create(placement) for name, placement in board.placements.items()},
        )
