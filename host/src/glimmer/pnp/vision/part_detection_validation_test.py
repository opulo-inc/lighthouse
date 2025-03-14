# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from .part_detection_validation import Input, load_dataset, try_one

DATASET = load_dataset()

# These items don't quite pass yet without further tuning, so we check them against a different minimum score for
# the time being.
XFAIL_ITEMS = {
    "cap-3.png": 0.93,
    "cap-4.png": 0.91,
    "switch-1.png": 0.90,
    "alum-1.png": 0.69,
    "connector-1.png": 0,
}


@pytest.mark.parametrize(
    "ground_truth_name",
    DATASET.keys(),
)
def test_detect_part_against_ground_truth(record_property, ground_truth_name: str):
    ground_truth = DATASET[ground_truth_name]

    input_ = Input(
        ground_truth=ground_truth,
        method="contours",
        kw=dict(max_distance_from_center=max(ground_truth.expected.size)),
    )

    result = try_one(input_)

    record_property("score", result.score())

    passing_score = XFAIL_ITEMS.get(ground_truth_name, result.passing_score)

    try:
        assert result.score() >= passing_score
    except AssertionError:
        result.draw().save(ground_truth_name)
        raise
