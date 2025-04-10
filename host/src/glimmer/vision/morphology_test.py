# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common.canvas2d.helpers import stack_images
from glimmer.common.testing import assert_images
from glimmer.vision.filters import threshold_binary

from . import morphology
from ._test_helpers import load_fiducial_image


def test_opening():
    src = load_fiducial_image()
    result = morphology.opening(src, morphology.rect(5), iterations=3)
    assert_images("auto", result)


def test_opening_ellipse():
    src = load_fiducial_image()
    result = morphology.opening(src, morphology.ellipse(5), iterations=3)
    assert_images("auto", result)


def test_opening_cross():
    src = load_fiducial_image()
    result = morphology.opening(src, morphology.cross(5), iterations=3)
    assert_images("auto", result)


def test_opening_iterations():
    src = load_fiducial_image()
    threshold_binary(src, 200)
    result1 = morphology.opening(src.copy(), morphology.rect(5), iterations=1)
    result2 = morphology.opening(src.copy(), morphology.rect(5), iterations=2)
    result3 = morphology.opening(src.copy(), morphology.rect(5), iterations=3)
    result = stack_images([result1, result2, result3], "vertical")
    assert_images("auto", result)


def test_closing():
    src = load_fiducial_image()
    result = morphology.closing(src, morphology.rect(5))
    assert_images("auto", result)


def test_erosion():
    src = load_fiducial_image()
    result = morphology.erosion(src, morphology.rect(5))
    assert_images("auto", result)


def test_dilation():
    src = load_fiducial_image()
    result = morphology.dialation(src, morphology.rect(5))
    assert_images("auto", result)
