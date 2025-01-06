# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from glimmer.common.format_units import mm

from .nozzle_detection_validation import run_detect_nozzle_against_known_data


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
    results = run_detect_nozzle_against_known_data(nozzle_size)
    mse = results.mean_squared_position_error_mm()

    assert (
        mse < max_error_mm
    ), f"mean squared error for {nozzle_size} higher than reference, {mm(mse):.2} > {mm(max_error_mm):.2}"

    print(f"{nozzle_size} mean squared error: {mm(results.mean_squared_position_error_mm())}")
