# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from glimmer.common.format_units import mm

from ._test_helpers import mangle_image
from .fiducial_detection_validation import load_fiducial_reference_dataset, run_detect_fiducials_against_dataset


@pytest.mark.slow
def test_detect_fiducials_against_known_data():
    dataset = load_fiducial_reference_dataset("homing-fiducial/sweep-x")
    results = run_detect_fiducials_against_dataset(dataset)
    mse = results.mean_squared_position_error_mm()

    max_error_mm = 0.00164

    assert mse < max_error_mm, f"mean squared error higher than reference, {mm(mse):.2} > {mm(max_error_mm):.2}"


@pytest.mark.slow
@pytest.mark.parametrize(
    ("mangle_method", "mangle_amount", "max_error_mm"),
    [
        ("darken", 0.5, 0.0017),
        ("lighten", 0.5, 0.0017),
        ("rescale-bright", 0.25, 0.0017),
        ("rescale-dark", 0.25, 0.0017),
        ("deep-fry", 0.2, 0.0017),
    ],
)
def test_detect_fiducals_against_mangled_images(mangle_method, mangle_amount, max_error_mm):
    dataset = load_fiducial_reference_dataset("homing-fiducial/sweep-x")

    # Reduce the number of images used for this, since it takes a long time to test against 30+ images and it doesn't
    # help us to do that.
    dataset.items = dataset.items[::5]

    for item in dataset.items:
        item.image = mangle_image(item.image, method=mangle_method, amount=mangle_amount)

    results = run_detect_fiducials_against_dataset(dataset)

    mse = results.mean_squared_position_error_mm()
    assert mse < max_error_mm, f"mean squared error higher than reference, {mm(mse):.2} > {mm(max_error_mm):.2}"

    print(f"{mangle_method=} {mangle_amount=} {mse=}")
