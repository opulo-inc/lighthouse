# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from glimmer.common.itertools_ext import first
from glimmer.vision.ground_truth import Input, try_all

from ._test_helpers import mangle_image
from .fiducial_detection_validation import GroundTruth, load_dataset, try_one


@pytest.mark.slow
@pytest.mark.parametrize(
    ("dataset_name", "passing_score"),
    [
        ("v3/top-camera/homing-fiducial/sweep-x", 0.97),
    ],
)
def test_detect_fiducials_against_known_data(dataset_name: str, passing_score: float):
    dataset = load_dataset(dataset_name)

    inputs = [Input(ground_truth=gt) for gt in dataset.values()]

    results = try_all(
        try_one=try_one,
        inputs=inputs,
    )

    mean_score = results.mean_score

    assert mean_score >= passing_score, (
        f"average score for {dataset_name} is lower than reference mininum {mean_score:.3f} < {passing_score:.3f}"
    )


@pytest.mark.slow
@pytest.mark.parametrize(
    ("dataset_name", "min_passed", "passing_score"),
    [
        ("v3/top-camera/homing-fiducial/sweep-brightness", 12, 0.96),
        ("v3/top-camera/homing-fiducial/sweep-contrast", 12, 0.96),
        ("v3/top-camera/homing-fiducial/sweep-exposure", 22, 0.96),
        ("v3/top-camera/homing-fiducial/sweep-gamma", 17, 0.95),
    ],
)
def test_detect_fiducials_against_known_sweep_data(dataset_name: str, min_passed: int, passing_score: float):
    dataset = load_dataset(dataset_name)

    inputs = [Input(ground_truth=gt) for gt in dataset.values()]

    results = try_all(
        try_one=try_one,
        inputs=inputs,
    )

    failed = list(results.failed)

    total_passed = len(results) - len(failed)

    assert total_passed >= min_passed, f"only {total_passed} items in {dataset_name} passed out of minimum {min_passed}"

    for item in results:
        if item.score == 0:
            continue

        assert item.score >= passing_score, (
            f"score for {dataset_name} : {item.input.ground_truth.image.name} is lower than mininum {item.score:.3f} < {passing_score:.3f}"
        )


@pytest.mark.slow
@pytest.mark.parametrize(
    ("mangle_method", "mangle_amount", "passing_score"),
    [
        ("darken", 0.5, 0.96),
        ("lighten", 0.5, 0.96),
        ("rescale-bright", 0.25, 0.97),
        ("rescale-dark", 0.25, 0.97),
        ("deep-fry", 0.2, 0.96),
    ],
)
def test_detect_fiducals_against_mangled_images(mangle_method, mangle_amount, passing_score, save_debug_image_name):
    dataset = load_dataset("v3/top-camera/homing-fiducial/sweep-x")
    # Only testing against one item in the dataset, since it doesn't help us to do this to all of them.
    gt = first(dataset.values())

    mangled_gt = GroundTruth(
        image=mangle_image(gt.image, method=mangle_method, amount=mangle_amount),
        value=gt.value,
    )

    result = try_one(Input(ground_truth=mangled_gt))

    if save_debug_image_name:
        result.draw().save(save_debug_image_name)

    assert result.score > passing_score
