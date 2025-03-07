# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import numpy as np
import pytest

from glimmer.vision.ground_truth import try_all

from .nozzle_detection_validation import Args, load_dataset, try_one


@pytest.mark.parametrize(
    ("nozzle_size", "min_mean_score"),
    [
        # NOTE: These values are based on empirical testing of the initial implementation - they are here to prevent
        # obvious regressions in performace. As we improve detection, these numbers should be adjusted.
        ("n045", 0.98),
        ("n08", 0.97),
        ("n14", 0.97),
        ("n24", 0.99),
        ("n40", 0.98),
        ("n75", 0.94),
    ],
)
def test_detect_nozzle_against_known_data(nozzle_size: str, min_mean_score: float):
    dataset = load_dataset(nozzle_size)

    result_set = try_all(
        try_one=try_one,
        ground_truth_set=list(dataset.values()),
        args_set=[Args()],
    )
    mean_score = np.mean(result_set.scores())

    assert mean_score >= min_mean_score, (
        f"average score for {nozzle_size} is lower than reference mininum {mean_score:.2f} < {min_mean_score:.2f}"
    )


@pytest.mark.parametrize("mangle_method", ["darken", "lighten", "rescale-bright", "rescale-dark", "deep-fry"])
def test_detect_nozzle_against_mangled_images(mangle_method):
    # NOTE: This currently only runs against the n045 dataset, as it probably isn't necessary to run these tests against
    # every nozzle size.
    min_mean_score = 0.97

    dataset = load_dataset("n045")
    args_set = [Args(mangle_kwargs=dict(method=mangle_method, amount=0.5))]

    result_set = try_all(
        try_one=try_one,
        ground_truth_set=list(dataset.values()),
        args_set=args_set,
    )
    mean_score = np.mean(result_set.scores())

    assert mean_score >= min_mean_score, (
        f"average score is lower than reference mininum {mean_score:.2f} < {min_mean_score:.2f}"
    )
