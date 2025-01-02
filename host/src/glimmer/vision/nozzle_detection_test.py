# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pytest

from glimmer.common import resources
from glimmer.common.math import Vec2D
from glimmer.common.testing import assert_images

from .camera_space import CameraSpace
from .image import VisionImage
from .nozzle_detection import detect_nozzle


def load_nozzle_img():
    return VisionImage.load(resources.path("v3/bottom-camera/nozzles/n045/snapshot-n-6-x-241.891-y-211.564.webp"))


def create_camera(src: VisionImage):
    return CameraSpace.create_from_known_properties(
        image_size=(src.width, src.height),
        pixels_per_mm=30.424999237060547,
        world_location=Vec2D(100, 100),
    )


def test_detect_nozzle_simple():
    img = load_nozzle_img()
    camera = create_camera(img)

    result = detect_nozzle(img, camera, create_checkpoints=True)

    x, y, r = result.image
    assert x == pytest.approx(img.width / 2, 1e-2)
    assert y == pytest.approx(img.height / 2, 1e-2)
    assert r == pytest.approx(6, 1e-1)

    x, y, r = result.world
    assert x == pytest.approx(100, 1e-1)
    assert y == pytest.approx(100, 1e-1)
    assert r == pytest.approx(0.2, 1e-1)

    assert img.checkpoints[-1].annotated is not None
    assert_images("auto", img.checkpoints[-1].annotated)
