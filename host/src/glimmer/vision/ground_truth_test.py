# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import numpy as np

from .ground_truth import IInput, SimpleGroundTruth, SimpleInput, SimpleResult, try_all
from .image import VisionImage

black_4x4_pixels = np.array([[0, 0, 0, 0] * 16], dtype=np.uint8).reshape((4, 4, 4))
black_4x4_image = VisionImage(black_4x4_pixels, name="black")
red_4x4_pixels = np.array([[255, 0, 0, 255] * 16], dtype=np.uint8).reshape((4, 4, 4))
red_4x4_image = VisionImage(red_4x4_pixels, name="red")
black_image_ground_truth = SimpleGroundTruth(image=black_4x4_image, expected=[0, 0, 0, 0])
red_image_ground_truth = SimpleGroundTruth(image=red_4x4_image, expected=[255, 0, 0, 0])


def average_pixel_value(image: VisionImage):
    return np.average(image.mat, axis=(0, 1))  # type: ignore


def test_simple_input_and_result():
    input = SimpleInput(ground_truth=black_image_ground_truth)

    actual = average_pixel_value(input.ground_truth.image)

    score = 1 if np.all(np.equal(input.ground_truth.expected, actual)) else 0

    result = SimpleResult.create(
        input=input,
        actual=actual,
        score=score,
        passing_score=1,
    )

    assert result.score() == 1
    assert result.passed()


def test_simple_try_all():
    def try_one(input: IInput):
        actual = average_pixel_value(input.ground_truth.image)
        score = 1 if np.all(np.equal(input.ground_truth.expected, actual)) else 0
        return SimpleResult.create(
            input=input,
            actual=actual,
            score=score,
            passing_score=1,
        )

    inputs = [
        SimpleInput(ground_truth=black_image_ground_truth),
        SimpleInput(ground_truth=red_image_ground_truth),
    ]
    result_set = try_all(try_one=try_one, inputs=inputs)

    assert len(result_set) == 2
    assert np.all(result_set.passed() == [True, False])
