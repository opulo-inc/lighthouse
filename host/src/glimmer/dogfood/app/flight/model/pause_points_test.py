# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from .last_action import LastActionType
from .pause_points import PausePoint, PausePointType


def test_pause_point_matches() -> None:
    # Match anything
    pp = PausePoint()

    assert pp.matches_values("board1", "placement", "part", LastActionType.STARTED_FLIGHT)

    # Match specific board, regardless of other fields
    pp = PausePoint(board="board1")
    assert pp.matches_values("board1", "placement", "part", LastActionType.STARTED_FLIGHT)
    assert not pp.matches_values("board2", "placement", "part", LastActionType.STARTED_FLIGHT)

    # Match specific board and placement, regardless of part/state
    pp = PausePoint(board="board1", placement="placement1")

    assert pp.matches_values("board1", "placement1", "part", LastActionType.STARTED_FLIGHT)
    assert not pp.matches_values("board1", "placement2", "part", LastActionType.STARTED_FLIGHT)
    assert not pp.matches_values("board2", "placement1", "part", LastActionType.STARTED_FLIGHT)

    # Match specific part and type, regardless of board/placement
    pp = PausePoint(part="part1", type=PausePointType.STARTED)
    assert pp.matches_values("board", "placement", "part1", LastActionType.STARTED_PLACEMENT)
    assert pp.matches_values("board2", "placement2", "part1", LastActionType.STARTED_PLACEMENT)
    assert not pp.matches_values("board", "placement", "part2", LastActionType.STARTED_BOARD)
    assert not pp.matches_values("board", "placement", "part1", LastActionType.FED)

    # Match failed and succeeded variants of the same state
    pp = PausePoint(type=PausePointType.FED)
    assert pp.matches_values("board", "placement", "part", LastActionType.FED)
    assert pp.matches_values("board", "placement", "part", LastActionType.FEED_FAILED)
    pp = PausePoint(type=PausePointType.PICKED)
    assert pp.matches_values("board", "placement", "part", LastActionType.PICKED)
    assert pp.matches_values("board", "placement", "part", LastActionType.PICK_FAILED)
    pp = PausePoint(type=PausePointType.ALIGNED)
    assert pp.matches_values("board", "placement", "part", LastActionType.ALIGNED)
    assert pp.matches_values("board", "placement", "part", LastActionType.ALIGN_FAILED)
