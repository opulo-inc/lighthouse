# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from pathlib import Path

import pytest

from glimmer.vision.ground_truth import try_all

from .nozzle_detection_validation import Input, load_datasets, try_one

DATASET = load_datasets()


# NOTE: These values are based on empirical testing of the initial implementation - they are here to prevent
# obvious regressions in performace. As we improve detection, these numbers should be adjusted.
MIN_SCORES = {
    "n045": 0.99,
    "n08": 0.98,
    "n14": 0.99,
    "n24": 0.99,
    "n40": 0.99,
    "n75": 0.94,
    "n045-2": 0.98,
}


@pytest.mark.slow
@pytest.mark.parametrize(
    "name",
    [
        "n045",
        "n08",
        "n14",
        "n24",
        "n40",
        "n75",
        "n045-2",
    ],
)
def test_detect_nozzle_against_known_data(name: str, save_debug_image_name):
    nozzle_dataset = DATASET[name]
    min_mean_score = MIN_SCORES[name]

    inputs = [Input(ground_truth=gt) for gt in nozzle_dataset.values()]

    results = try_all(
        try_one=try_one,
        inputs=inputs,
    )

    if save_debug_image_name:
        dst = Path(save_debug_image_name)

        for n, result in enumerate(results):
            outpath = dst.with_stem(f"{dst.stem}-{n}")
            result.draw().save(outpath)

    mean_score = results.mean_score
    assert mean_score >= min_mean_score, (
        f"average score for {name} is lower than reference mininum {mean_score:.2f} < {min_mean_score:.2f}"
    )


@pytest.mark.slow
@pytest.mark.parametrize("mangle_method", ["darken", "lighten", "rescale-bright", "rescale-dark", "deep-fry"])
def test_detect_nozzle_against_mangled_images(mangle_method):
    # NOTE: This currently only runs against the n045 dataset since its the hardest to detect. It probably isn't
    # necessary to run these tests against every nozzle size.
    nozzle_dataset = DATASET["n045"]
    inputs = [
        Input(
            ground_truth=gt,
            mangle_kw=dict(
                method=mangle_method,
                amount=0.5,
            ),
        )
        for gt in nozzle_dataset.values()
    ]

    results = try_all(
        try_one=try_one,
        inputs=inputs,
    )

    for result in results:
        assert result.passed
