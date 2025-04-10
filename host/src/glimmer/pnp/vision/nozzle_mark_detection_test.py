# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pytest

from glimmer.common.testing import assert_images

from ._test_helpers import load_nozzle_mark_image
from .nozzle_mark_detection import detect_nozzle_marks
from .result import is_success


def test_detect_nozzle_mark_simple():
    img = load_nozzle_mark_image()

    result = detect_nozzle_marks(
        image=img,
        diameter_mm=1.2,
    )

    assert is_success(result)

    assert len(result.marks) == 1

    x, y, r = result.marks[0].camera
    assert x == pytest.approx(0.05, rel=1e-3, abs=1e-2)
    assert y == pytest.approx(0.01, rel=1e-3, abs=1e-2)
    assert r == pytest.approx(0.6, rel=1e-3, abs=1e-2)

    assert_images("auto", result.create_timeline_chart())
