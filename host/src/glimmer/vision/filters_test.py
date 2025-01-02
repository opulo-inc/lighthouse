# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from glimmer.common import resources
from glimmer.common.testing import assert_images

from .filters import blur_gaussian, threshold_sauvola
from .image import VisionImage


def load_fiducial_img():
    return VisionImage.load(resources.path("v3/top-camera/misc/fiducial.webp"))


def test_blur_gaussian():
    src = load_fiducial_img()
    result = blur_gaussian(src, ksize=40)

    assert result.mat is src.mat, "should modify in place"

    assert_images("auto", result, tolerance=3)


def test_threshold_sauvola():
    src = load_fiducial_img()
    result = threshold_sauvola(src)

    assert result.mat is src.mat, "should modify in place"

    assert_images("auto", result)
