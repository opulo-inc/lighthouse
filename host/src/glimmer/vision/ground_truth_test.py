# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from dataclasses import dataclass
from typing import Any, override

import numpy as np

from .ground_truth import GroundTruth, Input, Result, try_all
from .image import VisionImage

black_4x4_pixels = np.array([[0, 0, 0, 0] * 16], dtype=np.uint8).reshape((4, 4, 4))
black_4x4_image = VisionImage(black_4x4_pixels, name="black")
red_4x4_pixels = np.array([[255, 0, 0, 255] * 16], dtype=np.uint8).reshape((4, 4, 4))
red_4x4_image = VisionImage(red_4x4_pixels, name="red")
black_image_ground_truth = GroundTruth(image=black_4x4_image, value=[0, 0, 0, 0])
red_image_ground_truth = GroundTruth(image=red_4x4_image, value=[255, 0, 0, 0])


def average_pixel_value(image: VisionImage) -> np.float64:
    return np.average(image.mat, axis=(0, 1))


@dataclass(kw_only=True, slots=True, frozen=True)
class SimpleResult(Result):
    input: Input
    actual: Any
    score_: float

    @property
    @override
    def score(self):
        return self.score_


def test_simple_input_and_result():
    input = Input(ground_truth=black_image_ground_truth)

    actual = average_pixel_value(input.ground_truth.image)

    score = 1 if np.all(np.equal(input.ground_truth.value, actual)) else 0

    result = SimpleResult(
        input=input,
        actual=actual,
        score_=score,
    )

    assert result.score == 1
    assert result.passed is True


def test_simple_try_all():
    def try_one(input: Input):
        actual = average_pixel_value(input.ground_truth.image)
        score = 1 if np.all(np.equal(input.ground_truth.value, actual)) else 0
        return SimpleResult(
            input=input,
            actual=actual,
            score_=score,
        )

    inputs = [
        Input(ground_truth=black_image_ground_truth),
        Input(ground_truth=red_image_ground_truth),
    ]
    result_set = try_all(try_one=try_one, inputs=inputs)

    assert len(result_set) == 2
    assert np.all(result_set.passed == [True, False])
