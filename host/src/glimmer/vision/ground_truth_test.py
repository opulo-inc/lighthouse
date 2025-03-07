# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import numpy as np

from .ground_truth import SimpleArgs, SimpleGroundTruth, SimpleResult, try_all
from .image import VisionImage

black_4x4_pixels = np.array([[0, 0, 0, 0] * 16], dtype=np.uint8).reshape((4, 4, 4))
black_4x4_image = VisionImage(black_4x4_pixels, name="black")
red_4x4_pixels = np.array([[255, 0, 0, 255] * 16], dtype=np.uint8).reshape((4, 4, 4))
red_4x4_image = VisionImage(red_4x4_pixels, name="red")
black_image_ground_truth = SimpleGroundTruth(image=black_4x4_image, expected=[0, 0, 0, 0])
red_image_ground_truth = SimpleGroundTruth(image=red_4x4_image, expected=[255, 0, 0, 0])


def average_pixel_value(image: VisionImage):
    return np.average(image.mat, axis=(0, 1))  # type: ignore


def test_simple():
    gt = black_image_ground_truth

    actual = average_pixel_value(gt.image)

    score = 1 if np.all(np.equal(gt.expected, actual)) else 0

    result = SimpleResult.create(
        ground_truth=gt,
        args=SimpleArgs(),
        actual=actual,
        score=score,
        passing_score=1,
    )

    assert result.score() == 1
    assert result.passed()


def test_simple_try_all():
    def try_one(gt, args):
        actual = average_pixel_value(gt.image)
        score = 1 if np.all(np.equal(gt.expected, actual)) else 0
        return SimpleResult.create(
            ground_truth=gt,
            args=args,
            actual=actual,
            score=score,
            passing_score=1,
        )

    ground_truth_set = [black_image_ground_truth, red_image_ground_truth]
    args_set = [SimpleArgs(), SimpleArgs()]
    result_set = try_all(try_one=try_one, ground_truth_set=ground_truth_set, args_set=args_set)

    assert len(result_set) == 4
    assert np.all(result_set.passed() == [[True, True], [False, False]])
