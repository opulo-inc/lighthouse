# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from .part_detection_validation import Params, load_dataset, try_one

dataset = load_dataset()


@pytest.mark.parametrize(
    "item_name",
    dataset.keys(),
)
def test_detect_part_against_ground_truth(record_property, item_name: str):
    item = dataset[item_name]
    params = Params(method="contours", preprocess_kwargs=dict(threshold=64))
    result = try_one(item, params)

    record_property("score", result.score)

    try:
        assert result.passed, f"{result.score} should be >= {result.passing_score}"
    except AssertionError:
        result.draw().save(item_name)
        raise
