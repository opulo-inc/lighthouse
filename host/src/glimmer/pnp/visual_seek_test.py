# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pytest

from glimmer.common.geometry import Vec2D
from glimmer.common.geometry.camera_pose import CameraPose
from glimmer.vision.image import VisionImage

from .visual_seek import VisualSeeker, VisualSeekResult


class TargetStub:
    def __init__(self, *, target: Vec2D, measure_error_factor: float = 1):
        super().__init__()
        self.position = Vec2D(0, 0)
        self.target = target
        self.moves = []
        self.measure_error_factor = measure_error_factor

    def move(self, x: float, y: float):
        dst = Vec2D(x, y)
        self.moves.append(dst)
        self.position = dst

    def snapshot(self) -> VisionImage:
        camera_pose = CameraPose.create_from_known_properties(
            image_size=(1280, 720),
            position=self.position,
            pixels_per_mm=10,
        )
        return VisionImage.create(0, 0, camera_pose=camera_pose)

    def measure(self, image: VisionImage) -> Vec2D:
        return (self.target - self.position).scale(self.measure_error_factor)


def test_visual_seek_simple():
    stub = TargetStub(target=Vec2D(5, 5))
    seeker = VisualSeeker(move_fn=stub.move, snapshot_fn=stub.snapshot, measure_fn=stub.measure)

    result = seeker.seek(starting_position=Vec2D(1, 1))

    assert isinstance(result, VisualSeekResult)

    assert result.next_measurement_position == (5, 5), "should report that the final position is (5, 5)"
    assert result.cumulative_offset == (4, 4), "should report that the overall offset from start to actual is (4, 4)"
    assert stub.position == (5, 5), "should end on the target position"
    assert stub.moves == [
        (1, 1),
        (5, 5),
    ], "should have moved twice: once to take the initial measurement, and once to move to the target position"


# TODO: Add tests for error.


def test_visual_seek_without_motion_comp_undershoot():
    stub = TargetStub(target=Vec2D(1, 1), measure_error_factor=0.8)
    seeker = VisualSeeker(move_fn=stub.move, snapshot_fn=stub.snapshot, measure_fn=stub.measure)
    tolerance = 0.01

    result = seeker.seek(
        starting_position=Vec2D(0, 0),
        tolerance=0.01,
        apply_motion_compensation=False,
    )

    assert isinstance(result, VisualSeekResult)
    assert result.cumulative_offset == (0.9984, 0.9984), (
        "should report that the final cumulative offset is slightly less than 1"
    )
    assert stub.position == pytest.approx((0.99, 0.99), rel=tolerance), "should end slightly below the target position"
    assert len(stub.moves) == 4, "should have used four iterations before falling below tolerance"


def test_visual_seek_with_motion_comp_undershoot():
    stub = TargetStub(target=Vec2D(1, 1), measure_error_factor=0.8)
    seeker = VisualSeeker(move_fn=stub.move, snapshot_fn=stub.snapshot, measure_fn=stub.measure)

    result = seeker.seek(starting_position=Vec2D(0, 0))

    assert isinstance(result, VisualSeekResult)
    assert result.next_measurement_position == (1, 1), "should report that the final position is (1, 1)"
    assert result.cumulative_offset == (1, 1), "should report that the overall offset from start to actual is (1, 1)"
    assert stub.position == (1, 1), "should end on the target position"
    assert len(stub.moves) > 2, "should take more than two iterations"


def test_visual_seek_with_motion_comp_overshoot():
    stub = TargetStub(target=Vec2D(1, 1), measure_error_factor=1.2)
    seeker = VisualSeeker(move_fn=stub.move, snapshot_fn=stub.snapshot, measure_fn=stub.measure)

    result = seeker.seek(starting_position=Vec2D(0, 0))

    assert isinstance(result, VisualSeekResult)
    assert result.next_measurement_position == (1, 1), "should report that the final position is (1, 1)"
    assert result.cumulative_offset == (1, 1), "should report that the overall offset from start to actual is (1, 1)"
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
    seeker = VisualSeeker(move_fn=stub.move, snapshot_fn=stub.snapshot, measure_fn=stub.measure)

    result = seeker.seek(starting_position=start)

    assert isinstance(result, VisualSeekResult)
    assert result.next_measurement_position == target
