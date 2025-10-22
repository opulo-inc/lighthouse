# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pytest

from glimmer.common.testing import assert_images
from glimmer.pnp.errors import DetectionError

from ._test_helpers import load_fiducial_image, load_plated_through_hole_image
from .fiducial_detection import detect_fiducials


def test_detect_fiducial_simple():
    img = load_fiducial_image()

    result = detect_fiducials(
        image=img,
        diameter_mm=1,
    )

    assert len(result.fiducials) == 1

    x, y, r = result.fiducials[0].image
    assert x == pytest.approx(img.width / 2, 1e-1, 1e-1)
    assert y == pytest.approx(img.height / 2, 1e-1, 1e-1)
    assert r == pytest.approx(img.camera_pose.pixels_per_mm / 2, 1e-1, 1e-1)

    x, y, r = result.fiducials[0].camera
    assert x == pytest.approx(0, 1e-1, 1e-1)
    assert y == pytest.approx(0, 1e-1, 1e-1)

    assert r == pytest.approx(0.5, 1e-1, 1e-1)

    assert_images("auto", result.create_chart())


def test_detect_fiducial_multiple():
    img = load_plated_through_hole_image()

    result = detect_fiducials(
        image=img,
    )

    assert len(result.fiducials) == 4

    assert_images("auto", result.create_chart())


def test_detect_fiducial_failure():
    img = load_fiducial_image()

    result = detect_fiducials(
        image=img,
        diameter_mm=5.0,
    )

    with pytest.raises(DetectionError):
        assert result.fiducial

    assert_images("auto", result.create_chart())
