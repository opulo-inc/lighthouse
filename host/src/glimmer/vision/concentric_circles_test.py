# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common import resources
from glimmer.common.testing import assert_images
from glimmer.vision.image import VisionImage

from ._test_helpers import load_fiducial_img
from .concentric_circles import find_concentric_circles


def test_find_concentric_circles_no_result():
    img = VisionImage.load(resources.path("images/red-4x4.png"))
    result = find_concentric_circles(img)
    assert result is None


def test_find_concentric_circles_simple():
    img = load_fiducial_img()

    result = find_concentric_circles(img=img, create_checkpoints=True)

    assert result is not None

    # should find one group with 4 circles for this test image
    assert len(result) == 1
    assert len(result[0]) == 4

    assert img.checkpoints[-1].annotated is not None
    assert_images("auto", img.checkpoints[-1].annotated)


def test_find_concentric_circles_multiple_groups():
    img = VisionImage.load(resources.path("v3/top-camera/misc/plated-through-hole.webp"))

    result = find_concentric_circles(
        img=img,
        min_radius=10,
        create_checkpoints=True,
    )

    assert result is not None

    # should find four groups with 2 circles each.
    assert len(result) == 4
    for group in result:
        assert len(group) == 2

    assert img.checkpoints[-1].annotated is not None
    assert_images("auto", img.checkpoints[-1].annotated)
