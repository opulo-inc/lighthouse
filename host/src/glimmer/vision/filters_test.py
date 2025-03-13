# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import numpy as np

from glimmer.common.testing import assert_images

from ._test_helpers import load_fiducial_img, load_nozzle_img
from .filters import (
    adjust_gamma,
    blur_gaussian,
    edge_preserving_filter,
    histogram,
    rescale_intensity,
    threshold_adaptive_otsu,
    threshold_distribution,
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


def test_threshold_distribution():
    src = load_fiducial_img()
    result, threshold = threshold_distribution(src, p=0.1)

    assert result.mat is src.mat, "should modify in place"
    assert threshold > 200

    assert_images("auto", result)


def test_threshold_distribution_low_dynamic_range():
    # Tests a specific edge case for threshold_distribution where the brightest pixels are far below the dynamic range,
    # ensuring that the maximum possible threshold still keeps some pixels instead of returning an empty (black) image.
    src = load_fiducial_img()
    src.to_grayscale()

    # Halve the dynamic range of the input image but just dividing every pixel by 2. The maximum pixel value is now 127.
    src.mat >>= 1  # type: ignore

    result, threshold = threshold_distribution(src, p=0.01)

    # The threshold should be 126 so that all pixels valued 127 are kept.
    assert threshold == 126

    assert_images("auto", result)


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


def test_masked_histogram():
    img = load_nozzle_img()
    hist = histogram(img, bins=16)

    mask = img.create_mask()
    mask.inset_circle(100)

    masked_hist = histogram(img, bins=16)

    assert np.any(hist != masked_hist)
