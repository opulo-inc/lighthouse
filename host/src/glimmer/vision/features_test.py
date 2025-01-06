# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from glimmer.common.testing import assert_images

from ._test_helpers import load_fiducial_img
from .features import canny_edge, canny_edge_auto_threshold


def test_canny_edge():
    src = load_fiducial_img()
    result = canny_edge(src)
    assert_images("auto", result, tolerance=50)


def test_canny_edge_auto():
    src = load_fiducial_img()
    result = canny_edge_auto_threshold(src)
    assert_images("auto", result, tolerance=50)


def test_canny_edge_auto_narrow():
    src = load_fiducial_img()
    result = canny_edge_auto_threshold(src, threshold_spread=0.1)
    assert_images("auto", result, tolerance=50)
