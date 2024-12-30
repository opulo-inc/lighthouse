# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pytest

from glimmer.common.testing import assert_images, resources

from .camera_space import CameraSpace
from .fiducial_detection import detect_fiducials
from .image import VisionImage


def load_fiducial_img():
    return VisionImage.load(resources.resolve("fiducial.webp"))


def test_detect_fiducial_simple():
    img = load_fiducial_img()
    camera = CameraSpace.create_passthrough(image_size=(img.width, img.height))

    fiducials = detect_fiducials(
        img=img,
        camera=camera,
        diameter_mm=72,
        create_checkpoints=True,
    )

    assert len(fiducials) == 1

    fid = fiducials[0]
    x, y, r = fid.image_x_y_r()

    assert x == pytest.approx(img.width / 2, 1e-2)
    assert y == pytest.approx(img.height / 2, 1e-2)
    assert r == pytest.approx(72 / 2, 1e-1)

    assert img.checkpoints[-1].annotated is not None
    assert_images("auto", img.checkpoints[-1].annotated)
