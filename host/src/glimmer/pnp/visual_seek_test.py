# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pytest

from glimmer.common.math import Vec2D

from .visual_seek import VisualSeeker


class TargetStub:
    def __init__(self, *, target: Vec2D, measure_error_factor: float = 1):
        super().__init__()
        self.location = Vec2D(0, 0)
        self.target = target
        self.moves = []
        self.measure_error_factor = measure_error_factor

    def move(self, x, y):
        dst = Vec2D(x, y)
        self.moves.append(dst)
        self.location = dst
        return dst

    def measure(self):
        return (self.target - self.location).scale(self.measure_error_factor)


def test_visual_seek_simple():
    stub = TargetStub(target=Vec2D(5, 5))
    seeker = VisualSeeker(move=stub.move, measure=stub.measure)

    result = seeker.seek(starting_location=Vec2D(1, 1))

    assert result.final_location == (5, 5), "should report that the final location is (5, 5)"
    assert result.offset_from_start == (4, 4), "should report that the overall offset from start to actual is (4, 4)"
    assert stub.location == (5, 5), "should end on the target location"
    assert stub.moves == [
        (1, 1),
        (5, 5),
    ], "should have moved twice: once to take the initial measurement, and once to move to the target location"


def test_visual_seek_without_motion_comp_undershoot():
    stub = TargetStub(target=Vec2D(1, 1), measure_error_factor=0.8)
    seeker = VisualSeeker(move=stub.move, measure=stub.measure)

    result = seeker.seek(starting_location=Vec2D(0, 0), use_motion_compensation=False)

    assert result.final_location == pytest.approx(
        (0.992, 0.992)
    ), "should report that the final location is slightly less than 1"
    assert stub.location == pytest.approx((0.992, 0.992)), "should end slightly below the target location"
    assert len(stub.moves) > 3, "should have used several iterations"


def test_visual_seek_with_motion_comp_undershoot():
    stub = TargetStub(target=Vec2D(1, 1), measure_error_factor=0.8)
    seeker = VisualSeeker(move=stub.move, measure=stub.measure)

    result = seeker.seek(starting_location=Vec2D(0, 0))

    assert result.final_location == (1, 1), "should report that the final location is (1, 1)"
    assert result.offset_from_start == (1, 1), "should report that the overall offset from start to actual is (1, 1)"
    assert stub.location == (1, 1), "should end on the target location"
    assert len(stub.moves) > 2, "should take more than two iterations"


def test_visual_seek_with_motion_comp_overshoot():
    stub = TargetStub(target=Vec2D(1, 1), measure_error_factor=1.2)
    seeker = VisualSeeker(move=stub.move, measure=stub.measure)

    result = seeker.seek(starting_location=Vec2D(0, 0))

    assert result.final_location == (1, 1), "should report that the final location is (1, 1)"
    assert result.offset_from_start == (1, 1), "should report that the overall offset from start to actual is (1, 1)"
    assert len(stub.moves) > 2, "should take more than two iterations"


@pytest.mark.parametrize(
    ("target", "start"),
    [
        (Vec2D(5, 5), Vec2D(1, 1)),
        (Vec2D(-5, -5), Vec2D(1, 1)),
        (Vec2D(5, -5), Vec2D(1, 1)),
        (Vec2D(-5, 5), Vec2D(1, 1)),
        (Vec2D(5, 5), Vec2D(-1, 1)),
        (Vec2D(5, 5), Vec2D(1, -1)),
        (Vec2D(5, 5), Vec2D(-1, -1)),
    ],
)
def test_visual_seek_quadrants_with_compensation(target: Vec2D, start: Vec2D):
    # This test ensures that VisualSeeker doesn't have any bias to any specific quadrants.
    stub = TargetStub(target=target, measure_error_factor=0.9)
    seeker = VisualSeeker(move=stub.move, measure=stub.measure)

    result = seeker.seek(starting_location=start)

    assert result.final_location == target
