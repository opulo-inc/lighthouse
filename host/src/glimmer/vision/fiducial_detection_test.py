# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pytest

from glimmer.common import resources
from glimmer.common.testing import assert_images

from .camera_space import CameraSpace
from .fiducial_detection import detect_fiducials
from .image import VisionImage


def load_fiducial_img():
    return VisionImage.load(resources.path("v3/top-camera/misc/fiducial.webp"))


def create_camera(src: VisionImage):
    return CameraSpace.create_from_known_properties(
        image_size=(src.width, src.height),
        pixels_per_mm=76.80001966080503,
    )


def test_detect_fiducial_simple():
    img = load_fiducial_img()
    camera = create_camera(img)

    fiducials = detect_fiducials(
        img=img,
        camera=camera,
        diameter_mm=1,
        create_checkpoints=True,
    )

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
