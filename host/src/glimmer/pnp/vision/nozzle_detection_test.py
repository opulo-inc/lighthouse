# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pytest

from glimmer.common import resources
from glimmer.common.geometry import Vec2D
from glimmer.common.testing import assert_images
from glimmer.vision import VisionImage

from ._test_helpers import load_nozzle_img
from .nozzle_detection import NozzleDetectionFailure, NozzleDetectionResult, detect_nozzle


def test_detect_nozzle_simple():
    image = load_nozzle_img()
    image.camera_pose = image.camera_pose.with_position(position=Vec2D(100, 100))

    result = detect_nozzle(image=image)

    assert isinstance(result, NozzleDetectionResult)

    x, y, r = result.tip.image
    assert x == pytest.approx(image.width / 2, 1e-2)
    assert y == pytest.approx(image.height / 2, 1e-2)
    assert r == pytest.approx(6, 1e-1)

    x, y, r = result.tip.camera
    assert x == pytest.approx(0, 1e-1, 1e-1)
    assert y == pytest.approx(0, 1e-1, 1e-1)
    assert r == pytest.approx(0.2, 1e-1, 1e-1)

    x, y, r = result.tip.world
    assert x == pytest.approx(100, 1e-1, 1e-1)
    assert y == pytest.approx(100, 1e-1, 1e-1)
    assert r == pytest.approx(0.2, 1e-1, 1e-1)

    assert_images("auto", result.create_annotation())


def test_detect_nozzle_no_result():
    img = VisionImage.load(resources.path("images/red-4x4.png"))
    img.camera_pose = img.camera_pose.with_position(position=Vec2D(100, 100))

    result = detect_nozzle(img)

    assert isinstance(result, NozzleDetectionFailure)
