# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pytest

from glimmer.common import resources
from glimmer.common.math import Vec2D
from glimmer.common.testing import assert_images
from glimmer.vision.image import VisionImage

from ._test_helpers import create_bottom_camera_pose, load_nozzle_img
from .nozzle_detection import detect_nozzle


def test_detect_nozzle_simple():
    img = load_nozzle_img()
    camera_pose = create_bottom_camera_pose(img, position=Vec2D(100, 100))

    result = detect_nozzle(img=img, camera_pose=camera_pose, create_checkpoints=True)

    img.save_checkpoints("snapshot-detect-nozzle.webp")

    assert result is not None

    x, y, r = result.image
    assert x == pytest.approx(img.width / 2, 1e-2)
    assert y == pytest.approx(img.height / 2, 1e-2)
    assert r == pytest.approx(6, 1e-1)

    x, y, r = result.camera
    assert x == pytest.approx(0, 1e-1, 1e-1)
    assert y == pytest.approx(0, 1e-1, 1e-1)
    assert r == pytest.approx(0.2, 1e-1, 1e-1)

    x, y, r = result.world
    assert x == pytest.approx(100, 1e-1, 1e-1)
    assert y == pytest.approx(100, 1e-1, 1e-1)
    assert r == pytest.approx(0.2, 1e-1, 1e-1)

    assert img.checkpoints[-1].annotated is not None
    assert_images("auto", img.checkpoints[-1].annotated)


def test_detect_nozzle_no_result():
    img = VisionImage.load(resources.path("images/red-4x4.png"))
    camera_pose = create_bottom_camera_pose(img, position=Vec2D(100, 100))

    result = detect_nozzle(img, camera_pose=camera_pose)

    assert result is None
