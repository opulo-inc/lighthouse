# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from .part_detection_validation import Input, load_dataset, try_one

DATASET = load_dataset()


@pytest.mark.parametrize(
    "ground_truth_name",
    DATASET.keys(),
)
def test_detect_part_against_ground_truth(record_property, ground_truth_name: str):
    ground_truth = DATASET[ground_truth_name]
    input_ = Input(ground_truth=ground_truth, method="contours")

    result = try_one(input_)

    record_property("score", result.score)

    try:
        assert result.passed, f"{result.score} should be >= {result.passing_score}"
    except AssertionError:
        result.draw().save(ground_truth_name)
        raise
