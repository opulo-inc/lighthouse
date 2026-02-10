# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common.testing import assert_images

from ._test_helpers import load_fiducial_image, load_nozzle_image
from .filters import (
    adjust_gamma,
    blur_gaussian,
    edge_preserving_filter,
    rescale_intensity,
    threshold_adaptive_otsu,
    threshold_distribution,
    threshold_otsu,
    threshold_sauvola,
)


def test_blur_gaussian():
    src = load_fiducial_image()
    result = blur_gaussian(src, ksize=40)

    assert result.mat is src.mat, "should modify in place"

    assert_images("auto", result, tolerance=3)


def test_edge_preserving_filter():
    src = load_fiducial_image()
    result = edge_preserving_filter(src)

    assert result.mat is src.mat, "should modify in place"

    assert_images("auto", result, tolerance=3)


def test_threshold_distribution():
    src = load_fiducial_image()
    result, threshold = threshold_distribution(src, p=0.9)

    assert result.mat is src.mat, "should modify in place"
    assert threshold > 200

    assert_images("auto", result)


def test_threshold_distribution_low_dynamic_range():
    # Tests a specific edge case for threshold_distribution where the brightest pixels are far below the dynamic range,
    # ensuring that the maximum possible threshold still keeps some pixels instead of returning an empty (black) image.
    src = load_fiducial_image()
    src.to_grayscale()

    # Halve the dynamic range of the input image but just dividing every pixel by 2. The maximum pixel value is now 127.
    src.mat >>= 1  # pyright: ignore[reportOperatorIssue] - type hints are incorrect

    result, threshold = threshold_distribution(src, p=0.99)

    # The threshold should be 126 so that all pixels valued 127 are kept.
    assert threshold == 126

    assert_images("auto", result)


def test_threshold_sauvola():
    src = load_fiducial_image()
    result = threshold_sauvola(src)

    assert result.mat is src.mat, "should modify in place"

    assert_images("auto", result)


def test_threshold_otsu():
    src = load_fiducial_image()
    result, threshold = threshold_otsu(src)

    assert result.mat is src.mat, "should modify in place"
    assert threshold > 100

    assert_images("auto", result)


def test_threshold_adaptive_otsu():
    src = load_fiducial_image()
    result, threshold = threshold_adaptive_otsu(src)

    assert result.mat is src.mat, "should modify in place"
    assert threshold > 80

    assert_images("auto", result)


def test_adjust_gamma():
    src = load_nozzle_image()
    result = adjust_gamma(src, gamma=0.5)
    assert_images("auto", result)


def test_rescale_intensity():
    src = load_nozzle_image()
    result = rescale_intensity(src, out_range=(127, 255))
    assert_images("auto", result)
