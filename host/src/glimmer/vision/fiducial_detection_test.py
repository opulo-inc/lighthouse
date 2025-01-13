# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pytest

from glimmer.common.testing import assert_images

from ._test_helpers import create_top_camera_transform, load_fiducial_img
from .fiducial_detection import detect_fiducials


def test_detect_fiducial_simple():
    img = load_fiducial_img()
    camera = create_top_camera_transform(img)

    fiducials = detect_fiducials(
        img=img,
        camera_transform=camera,
        diameter_mm=1,
        create_checkpoints=True,
    )

    assert fiducials is not None
    assert len(fiducials) == 1

    x, y, r = fiducials[0].image
    assert x == pytest.approx(img.width / 2, 1e-1, 1e-1)
    assert y == pytest.approx(img.height / 2, 1e-1, 1e-1)
    assert r == pytest.approx(camera.pixels_per_mm / 2, 1e-1, 1e-1)

    x, y, r = fiducials[0].world
    assert x == pytest.approx(0, 1e-1, 1e-1)
    assert y == pytest.approx(0, 1e-1, 1e-1)
    assert r == pytest.approx(0.5, 1e-1, 1e-1)

    assert img.checkpoints[-1].annotated is not None
    assert_images("auto", img.checkpoints[-1].annotated)
