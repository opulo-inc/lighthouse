# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pytest

from glimmer.common.testing import assert_images, resources

from .camera_space import CameraSpace
from .image import VisionImage
from .nozzle_mark_detection import detect_nozzle_marks


def load_fiducial_img():
    return VisionImage.load(resources.resolve("nozzle-mark-n045.webp"))


def test_detect_nozzle_mark_simple():
    img = load_fiducial_img()
    camera = CameraSpace.create_passthrough(image_size=(img.width, img.height))

    marks = detect_nozzle_marks(
        img=img,
        camera=camera,
        diameter_mm=90,
        create_checkpoints=True,
    )

    assert len(marks) == 1

    fid = marks[0]
    x, y, r = fid.image_x_y_r()

    assert x == pytest.approx(img.width / 2, 1e-2)
    assert y == pytest.approx(img.height / 2, 1e-2)
    assert r == pytest.approx(90 / 2, 1e-1)

    assert img.checkpoints[-1].annotated is not None
    assert_images("auto", img.checkpoints[-1].annotated)
