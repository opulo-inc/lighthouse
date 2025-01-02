# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from glimmer.common import resources
from glimmer.common.testing import assert_images

from .features import canny_edge
from .image import VisionImage


def load_img():
    return VisionImage.load(resources.path("v3/top-camera/misc/fiducial.webp"))


def test_canny_edge():
    src = load_img()
    result = canny_edge(src)
    assert_images("auto", result, tolerance=50)
