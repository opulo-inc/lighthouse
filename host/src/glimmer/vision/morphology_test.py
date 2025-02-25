# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common.testing import assert_images

from . import morphology
from ._test_helpers import load_fiducial_img


def test_opening():
    src = load_fiducial_img()
    result = morphology.opening(src, morphology.rect(5))
    assert_images("auto", result)


def test_opening_ellipse():
    src = load_fiducial_img()
    result = morphology.opening(src, morphology.ellipse(5))
    assert_images("auto", result)


def test_opening_cross():
    src = load_fiducial_img()
    result = morphology.opening(src, morphology.cross(5))
    assert_images("auto", result)


def test_closing():
    src = load_fiducial_img()
    result = morphology.closing(src, morphology.rect(5))
    assert_images("auto", result)


def test_erosion():
    src = load_fiducial_img()
    result = morphology.erosion(src, morphology.rect(5))
    assert_images("auto", result)


def test_dilation():
    src = load_fiducial_img()
    result = morphology.dialation(src, morphology.rect(5))
    assert_images("auto", result)
