# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from glimmer.common.format_units import mm

from ._test_helpers import mangle_image
from .nozzle_detection_validation import load_nozzle_reference_dataset, run_detect_nozzle_against_dataset


@pytest.mark.parametrize(
    ("nozzle_size", "max_error_mm"),
    [
        # NOTE: These values are based on empirical testing of the initial implementation - they are here to prevent
        # obvious regressions in performace. As we improve detection, these numbers should be adjusted.
        ("n045", 0.003),
        ("n08", 0.007),
        ("n14", 0.160),
        ("n24", 0.103),
        ("n40", 0.116),
        ("n75", 0.097),
    ],
)
def test_detect_nozzle_against_known_data(nozzle_size: str, max_error_mm: float):
    dataset = load_nozzle_reference_dataset(nozzle_size)
    results = run_detect_nozzle_against_dataset(dataset)
    mse = results.mean_squared_position_error_mm()

    assert (
        mse < max_error_mm
    ), f"mean squared error for {nozzle_size} higher than reference, {mm(mse):.2} > {mm(max_error_mm):.2}"


@pytest.mark.parametrize("mangle_method", ["darken", "lighten", "rescale-bright", "rescale-dark", "deep-fry"])
def test_detect_nozzle_against_mangled_images(mangle_method):
    # NOTE: This currently only runs against the n045 dataset, it probably isn't necessary to run these tests against
    # every nozzle size.
    max_error_mm = 0.004

    dataset = load_nozzle_reference_dataset("n045")

    for item in dataset.items:
        item.img = mangle_image(item.img, method=mangle_method, amount=0.5)

    results = run_detect_nozzle_against_dataset(dataset)

    mse = results.mean_squared_position_error_mm()
    assert mse < max_error_mm, f"mean squared error higher than reference, {mm(mse):.2} > {mm(max_error_mm):.2}"
