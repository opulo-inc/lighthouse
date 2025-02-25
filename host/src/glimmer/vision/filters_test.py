# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from glimmer.common.testing import assert_images

from ._test_helpers import load_fiducial_img, load_nozzle_img
from .filters import (
    adjust_gamma,
    blur_gaussian,
    edge_preserving_filter,
    rescale_intensity,
    threshold_adaptive_otsu,
    threshold_otsu,
    threshold_sauvola,
)


def test_blur_gaussian():
    src = load_fiducial_img()
    result = blur_gaussian(src, ksize=40)

    assert result.mat is src.mat, "should modify in place"

    assert_images("auto", result, tolerance=3)


def test_edge_preserving_filter():
    src = load_fiducial_img()
    result = edge_preserving_filter(src)

    assert result.mat is src.mat, "should modify in place"

    assert_images("auto", result, tolerance=3)


def test_threshold_sauvola():
    src = load_fiducial_img()
    result = threshold_sauvola(src)

    assert result.mat is src.mat, "should modify in place"

    assert_images("auto", result)


def test_threshold_otsu():
    src = load_fiducial_img()
    result, threshold = threshold_otsu(src)

    assert result.mat is src.mat, "should modify in place"
    assert threshold > 100

    assert_images("auto", result)


def test_threshold_adaptive_otsu():
    src = load_fiducial_img()
    result, threshold = threshold_adaptive_otsu(src)

    assert result.mat is src.mat, "should modify in place"
    assert threshold > 80

    assert_images("auto", result)


def test_adjust_gamma():
    src = load_nozzle_img()
    result = adjust_gamma(src, gamma=0.5)
    assert_images("auto", result)


def test_rescale_intensity():
    src = load_nozzle_img()
    result = rescale_intensity(src, out_range=(127, 255))
    assert_images("auto", result)
