# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from glimmer.common.testing import assert_images

from ._test_helpers import load_fiducial_img
from .features import canny_edge


def test_canny_edge():
    src = load_fiducial_img()
    result = canny_edge(src)
    assert_images("auto", result, tolerance=50)
