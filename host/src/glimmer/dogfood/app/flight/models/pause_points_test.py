# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from .pause_points import FailurePoint, PausePoint, PausePoints
from .placement import PlacementState


def test_pause_point_matches() -> None:
    # Match anything
    pp = PausePoint()

    assert pp.matches("board1", "placement", "part", PlacementState.STARTED)

    # Match specific board, regardless of other fields
    pp = PausePoint(board="board1")
    assert pp.matches("board1", "placement", "part", PlacementState.STARTED)
    assert not pp.matches("board2", "placement", "part", PlacementState.STARTED)

    # Match specific board and placement, regardless of part/state
    pp = PausePoint(board="board1", placement="placement1")

    assert pp.matches("board1", "placement1", "part", PlacementState.STARTED)
    assert not pp.matches("board1", "placement2", "part", PlacementState.STARTED)
    assert not pp.matches("board2", "placement1", "part", PlacementState.STARTED)

    # Match specific part and state, regardless of board/placement
    pp = PausePoint(part="part1", state=PlacementState.STARTED)
    assert pp.matches("board", "placement", "part1", PlacementState.STARTED)
    assert pp.matches("board2", "placement2", "part1", PlacementState.STARTED)
    assert not pp.matches("board", "placement", "part2", PlacementState.STARTED)
    assert not pp.matches("board", "placement", "part1", PlacementState.FEED_FAILED)


def test_pause_points():
    pps = PausePoints()

    pp1 = pps.add(board="board1", placement="placement", part="part", state=PlacementState.STARTED)

    assert pps.matches("board1", "placement", "part", PlacementState.STARTED) == pp1
    assert pps.matches("board1", "placement", "part", PlacementState.PLACED) is None

    # Remove the pause point, but use a different instance with the same data. Set semantics should ensure it is removed.
    pps.pause_points.remove(
        PausePoint(board="board1", placement="placement", part="part", state=PlacementState.STARTED)
    )

    assert pps.matches("board1", "placement", "part", PlacementState.STARTED) is None

    fp = pps.matches("board1", "placement", "part", PlacementState.FEED_FAILED)
    assert isinstance(fp, FailurePoint)
