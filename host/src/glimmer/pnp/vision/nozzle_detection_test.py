# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pytest

from glimmer.common import resources
from glimmer.common.geometry import Vec2D
from glimmer.common.testing import assert_images
from glimmer.vision import VisionImage

from ._test_helpers import load_nozzle_image
from .nozzle_detection import detect_nozzle
from .result import is_failure, is_success


def test_detect_nozzle_simple():
    image = load_nozzle_image()
    image.camera_pose = image.camera_pose.with_position(position=Vec2D(100, 100))

    result = detect_nozzle(image=image)

    assert is_success(result)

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

    assert_images("auto", result.create_timeline_chart())


def test_detect_nozzle_no_result():
    img = VisionImage.load(resources.path("images/red-4x4.png"))
    img.camera_pose = img.camera_pose.with_position(position=Vec2D(100, 100))

    result = detect_nozzle(img)

    assert is_failure(result)
