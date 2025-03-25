# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from collections.abc import Sequence

import pytest

from glimmer.common.geometry import Vec2D, Vec2DLike

from .backlash_compensation import OneSidedBacklashCompensation


@pytest.mark.parametrize(
    ("start", "end", "moves"),
    [
        # Not moving yields no extra moves
        ((0, 0), (0, 0), [(0, 0)]),
        # Moving in the preferred direction in both axes yield no extra moves
        ((0, 0), (1, 1), [(1, 1)]),
        # Moving against the preferred direction in both axes yields an extra move
        ((0, 0), (-1, -1), [(-2, -2), (-1, -1)]),
        # Moving in the preferred direction along a single axis only yields no extra moves.
        ((0, 0), (1, 0), [(1, 0)]),
        ((0, 0), (0, 1), [(0, 1)]),
        # Moving against the preferred direction along a single axis only yields an extra move
        ((0, 0), (-1, 0), [(-2, 0), (-1, 0)]),
        ((0, 0), (0, -1), [(0, -2), (0, -1)]),
        # Same as the two-axis cases above, just shifted to test non-origin moves.
        ((10, 10), (11, 11), [(11, 11)]),
        ((10, 10), (9, 9), [(8, 8), (9, 9)]),
    ],
)
def test_one_sided_backlash_compensation(start: Vec2DLike, end: Vec2DLike, moves: Sequence[Vec2DLike]):
    comp = OneSidedBacklashCompensation(direction=Vec2D(1, 1))

    result = list(comp.apply(Vec2D.create(start), Vec2D.create(end)))
    assert result == moves
