# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pytest

from glimmer.common.testing import assert_images

from ._test_helpers import load_fiducial_img
from .fiducial_detection import FiducialDetectionResult, detect_fiducials


def test_detect_fiducial_simple():
    img = load_fiducial_img()

    result = detect_fiducials(
        image=img,
        diameter_mm=1,
    )

    assert isinstance(result, FiducialDetectionResult)
    assert len(result.fiducials) == 1

    x, y, r = result.fiducials[0].image
    assert x == pytest.approx(img.width / 2, 1e-1, 1e-1)
    assert y == pytest.approx(img.height / 2, 1e-1, 1e-1)
    assert r == pytest.approx(img.camera_pose.pixels_per_mm / 2, 1e-1, 1e-1)

    x, y, r = result.fiducials[0].camera
    assert x == pytest.approx(0, 1e-1, 1e-1)
    assert y == pytest.approx(0, 1e-1, 1e-1)
    assert r == pytest.approx(0.5, 1e-1, 1e-1)

    assert img.last_annotation is not None
    assert_images("auto", img.last_annotation)
