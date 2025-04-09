# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pytest

from glimmer.common.testing import assert_images

from ._test_helpers import load_nozzle_mark_img
from .nozzle_mark_detection import NozzleMarkDetectionResult, detect_nozzle_marks


def test_detect_nozzle_mark_simple():
    img = load_nozzle_mark_img()

    result = detect_nozzle_marks(
        image=img,
        diameter_mm=1.2,
    )

    assert isinstance(result, NozzleMarkDetectionResult)

    assert len(result.marks) == 1

    x, y, r = result.marks[0].image
    assert x == pytest.approx(img.width / 2, 1e-2)
    assert y == pytest.approx(img.height / 2, 1e-2)
    assert r == pytest.approx(90 / 2, 1e-1)

    assert_images("auto", result.create_annotation())
