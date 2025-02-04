# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from glimmer.common.testing import assert_images

from ._test_helpers import load_fiducial_img
from .annotation import Annotator
from .contours import find_contours
from .features import canny_edge


def load_fiducial_img_edges():
    return canny_edge(load_fiducial_img(), low_threshold=150, high_threshold=200)


def test_find_contours():
    img = load_fiducial_img_edges()

    contours = find_contours(img)

    assert len(contours)

    ann = Annotator(img)
    ann.draw_polylines_px(contours, closed=True)

    assert_images("auto", ann)


def test_find_contours_filter_by_area():
    img = load_fiducial_img_edges()

    # should pluck the central fiducial circle only
    contours = find_contours(img, min_area=4400, max_area=4500)
    assert len(contours) == 1

    ann = Annotator(img)
    ann.draw_polylines_px(contours, closed=True)

    assert_images("auto", ann)


def test_find_contours_filter_by_arc_length():
    img = load_fiducial_img_edges()

    # should pluck the four L shaped gridlines at the edges of the image.
    contours = find_contours(img, min_arc_length=1100, max_arc_length=1300)
    assert len(contours) == 4

    ann = Annotator(img)
    ann.draw_polylines_px(contours)

    assert_images("auto", ann)


def test_find_contours_filter_hull_area():
    img = load_fiducial_img_edges()

    # should pluck the central fiducial circle only
    contours = find_contours(img, min_hull_area=4400, max_hull_area=4500)
    assert len(contours) == 1

    ann = Annotator(img)
    ann.draw_polylines_px(contours, closed=True)

    assert_images("auto", ann)


def test_find_contours_filter_hull_perimeter():
    img = load_fiducial_img_edges()

    # Should pluck the central fiducial, but this returns two contours with similar area.
    contours = find_contours(img, min_hull_perimeter=230, max_hull_perimeter=240)
    assert len(contours) == 2

    ann = Annotator(img)
    ann.draw_polylines_px(contours, closed=True)

    assert_images("auto", ann)


def test_find_contours_filter_hull_circularity():
    img = load_fiducial_img_edges()

    # Should pluck the circle *around* the central fiducial. It returns two nearly identical contours
    contours = find_contours(img, min_hull_circularity=0.999)
    assert len(contours) == 2

    ann = Annotator(img)
    ann.draw_polylines_px(contours, closed=True)

    assert_images("auto", ann)
