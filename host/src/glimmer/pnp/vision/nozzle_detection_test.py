# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pytest

from glimmer.common import resources
from glimmer.common.geometry import Vec2
from glimmer.common.testing import assert_images
from glimmer.pnp.errors import DetectionError
from glimmer.vision import VisionImage

from ._test_helpers import load_nozzle_image
from .nozzle_detection import detect_nozzle

# NOTE: These are **very** simple tests that just make sure it can find something, see nozzle_detection_validation
# for the full suite.


def test_detect_nozzle_simple():
    image = load_nozzle_image()
    image.camera_pose = image.camera_pose.with_position(position=Vec2(100, 100))

    result = detect_nozzle(image=image)

    x, y, r = result.tip.image
    assert x == pytest.approx(image.width / 2, 1e-2)
    assert y == pytest.approx(image.height / 2, 1e-2)
    assert r == pytest.approx(6, 3e-1)

    x, y, r = result.tip.camera
    assert x == pytest.approx(0, 1e-1, 1e-1)
    assert y == pytest.approx(0, 1e-1, 1e-1)
    assert r == pytest.approx(0.2, 1e-1, 1e-1)

    x, y, r = result.tip.world
    assert x == pytest.approx(100, 1e-1, 1e-1)
    assert y == pytest.approx(100, 1e-1, 1e-1)
    assert r == pytest.approx(0.2, 1e-1, 1e-1)

    assert_images("auto", result.create_chart())


def test_detect_nozzle_no_result():
    img = VisionImage.load(resources.path("images/red-4x4.png"))
    img.camera_pose = img.camera_pose.with_position(position=Vec2(100, 100))

    with pytest.raises(DetectionError):
        detect_nozzle(img)


def test_crop_indifference(save_debug_image_name):
    # Checks that cropping doesn't cause massive differences in outcome. There's still a small difference because of how
    # adaptive thresholding works, but it shouldn't be massive.
    img0 = load_nozzle_image()
    img1 = img0.copy()

    result0 = detect_nozzle(image=img0, crop=False)
    result1 = detect_nozzle(image=img1, crop=True)

    tip0 = result0.tip
    tip1 = result1.tip

    if save_debug_image_name:
        result0.annotated_image.save(f"uncropped-{save_debug_image_name}")
        result1.annotated_image.save(f"cropped-{save_debug_image_name}")

    assert tip0.camera.xy.is_close(tip1.camera.xy, 0.001, 0.01)
