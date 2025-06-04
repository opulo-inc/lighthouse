# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pytest

from glimmer.common.geometry import CameraPose, Vec2
from glimmer.vision import VisionImage

from .visual_seeker import VisualSeeker


class TargetStub:
    def __init__(self, *, target: Vec2, measure_error_factor: float = 1):
        super().__init__()
        self.position = Vec2(0, 0)
        self.target = target
        self.moves = []
        self.measure_error_factor = measure_error_factor

    def move(self, x: float, y: float):
        dst = Vec2(x, y)
        self.moves.append(dst)
        self.position = dst

    def capture(self) -> VisionImage:
        camera_pose = CameraPose.create_from_known_properties(
            image_size=(1280, 720),
            position=self.position,
            pixels_per_mm=10,
        )
        return VisionImage.create(0, 0, camera_pose=camera_pose)

    def measure(self, image: VisionImage) -> Vec2:
        return (self.target - self.position).scale(self.measure_error_factor)


def test_visual_seek_simple():
    stub = TargetStub(target=Vec2(5, 5))
    seeker = VisualSeeker(move_fn=stub.move, capture_image_fn=stub.capture, measure_fn=stub.measure)

    result = seeker.seek(starting_position=Vec2(1, 1))

    assert result.final_position == (5, 5), "should report that the final position is (5, 5)"
    assert result.total_motion == (4, 4), "should report that the total movement is (4, 4)"
    assert stub.position == (5, 5), "should end on the target position"
    assert result.final_position == stub.position, (
        "should report that the final position is the same as the stub position"
    )
    assert stub.moves == [
        (1, 1),
        (5, 5),
    ], "should have moved twice: once to take the initial measurement, and once to move to the target position"


# TODO: Add tests for error.


def test_visual_seek_without_motion_comp_undershoot():
    stub = TargetStub(target=Vec2(1, 1), measure_error_factor=0.8)
    seeker = VisualSeeker(move_fn=stub.move, capture_image_fn=stub.capture, measure_fn=stub.measure)
    tolerance = 0.01

    result = seeker.seek(
        starting_position=Vec2(0, 0),
        tolerance=0.01,
        apply_motion_compensation=False,
    )

    assert result.total_motion == pytest.approx((0.99, 0.99), rel=tolerance), (
        "should report that the total motion is slightly less than 1"
    )
    assert stub.position == pytest.approx((0.99, 0.99), rel=tolerance), "should end slightly below the target position"
    assert result.final_position == stub.position, (
        "should report that the final position is the same as the stub position"
    )
    assert len(stub.moves) == 4, "should have used four iterations before falling below tolerance"


def test_visual_seek_with_motion_comp_undershoot():
    stub = TargetStub(target=Vec2(1, 1), measure_error_factor=0.8)
    seeker = VisualSeeker(move_fn=stub.move, capture_image_fn=stub.capture, measure_fn=stub.measure)

    result = seeker.seek(starting_position=Vec2(0, 0))

    assert result.final_position == (1, 1), "should report that the final position is (1, 1)"
    assert result.total_motion == (1, 1), "should report that the overall motion from start to end is (1, 1)"
    assert stub.position == (1, 1), "should end on the target position"
    assert result.final_position == stub.position, (
        "should report that the final position is the same as the stub position"
    )
    assert len(stub.moves) > 2, "should take more than two iterations"


def test_visual_seek_with_motion_comp_overshoot():
    stub = TargetStub(target=Vec2(1, 1), measure_error_factor=1.2)
    seeker = VisualSeeker(move_fn=stub.move, capture_image_fn=stub.capture, measure_fn=stub.measure)

    result = seeker.seek(starting_position=Vec2(0, 0))

    assert result.final_position == (1, 1), "should report that the final position is (1, 1)"
    assert result.total_motion == (1, 1), "should report that the overall motion from start to end is (1, 1)"
    assert result.final_position == stub.position, (
        "should report that the final position is the same as the stub position"
    )
    assert len(stub.moves) > 2, "should take more than two iterations"


@pytest.mark.parametrize(
    ("target", "start"),
    [
        (Vec2(5, 5), Vec2(1, 1)),
        (Vec2(-5, -5), Vec2(1, 1)),
        (Vec2(5, -5), Vec2(1, 1)),
        (Vec2(-5, 5), Vec2(1, 1)),
        (Vec2(5, 5), Vec2(-1, 1)),
        (Vec2(5, 5), Vec2(1, -1)),
        (Vec2(5, 5), Vec2(-1, -1)),
    ],
)
def test_visual_seek_quadrants_with_compensation(target: Vec2, start: Vec2):
    # This test ensures that VisualSeeker doesn't have any bias to any specific quadrants.
    stub = TargetStub(target=target, measure_error_factor=0.9)
    seeker = VisualSeeker(move_fn=stub.move, capture_image_fn=stub.capture, measure_fn=stub.measure)

    result = seeker.seek(starting_position=start)

    assert result.final_position == target
