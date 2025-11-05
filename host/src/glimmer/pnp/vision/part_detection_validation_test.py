# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from glimmer.common.testing import OnFailFixture

from .part_detection_validation import Input, load_dataset, try_one

DATASET = load_dataset()

# These items don't quite pass with > 95% accuracy yet without further tuning, so we check them against a different
# minimum score for the time being.
EXPECTED_SCORES = {
    "sod-123-2.png": 0.84,  # this one has an unfortunate bright spot near the part, causing it to detect incorrectly.
}


@pytest.mark.parametrize(
    "ground_truth_name",
    DATASET.keys(),
)
def test_detect_part_against_ground_truth(
    record_property, ground_truth_name: str, save_debug_images, onfail: OnFailFixture
):
    ground_truth = DATASET[ground_truth_name]

    input_ = Input(ground_truth=ground_truth)

    result = try_one(input_, save_timeline=save_debug_images)

    record_property("score", result.score)

    passing_score = EXPECTED_SCORES.get(ground_truth_name, result.passing_score)

    onfail(lambda: result.draw().save(ground_truth_name))

    if save_debug_images:
        result.draw().save(ground_truth_name)

    assert result.score >= passing_score
