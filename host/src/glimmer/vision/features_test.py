# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from glimmer.common.testing import assert_images
from glimmer.vision.annotation import Annotator

from ._test_helpers import load_fiducial_image
from .features import (
    canny_edge,
    canny_edge_auto_threshold,
    corners_harris,
    corners_shi_tomasi,
    corners_subpix,
)


def test_canny_edge():
    src = load_fiducial_image()
    result = canny_edge(src)
    assert_images("auto", result, tolerance=50)


def test_canny_edge_auto():
    src = load_fiducial_image()
    result = canny_edge_auto_threshold(src)
    assert_images("auto", result, tolerance=50)


def test_canny_edge_auto_narrow():
    src = load_fiducial_image()
    result = canny_edge_auto_threshold(src, threshold_spread=0.1)
    assert_images("auto", result, tolerance=50)


def test_corners_shi_tomasi():
    src = load_fiducial_image()
    results = corners_shi_tomasi(src, quality_level=0.5, min_distance=50)
    ann = Annotator(src)

    for x, y in results:
        ann.draw_circle_marker(x, y, 3)

    assert_images("auto", ann, tolerance=50)


def test_corners_shi_tomasi_empty():
    src = load_fiducial_image()
    results = corners_shi_tomasi(src, quality_level=10)
    ann = Annotator(src)

    for x, y in results:
        ann.draw_circle_marker(x, y, 3)

    assert_images("auto", ann, tolerance=50)


def test_corners_harris():
    src = load_fiducial_image()
    results = corners_harris(src, quality_level=0.2, min_distance=20)
    ann = Annotator(src)

    for x, y in results:
        ann.draw_circle_marker(x, y, 3)

    assert_images("auto", ann, tolerance=50)


def test_corners_subpix():
    src = load_fiducial_image()
    corners = corners_harris(src, quality_level=0.2, min_distance=20)
    results = corners_subpix(src, corners=corners)

    ann = Annotator(src)

    for x, y in results:
        ann.draw_circle_marker(x, y, 3)

    assert_images("auto", ann, tolerance=50)
