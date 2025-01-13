# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import itertools
import random

import pytest

from glimmer.common.testing import assert_images

from ._test_helpers import create_top_camera_transform, load_fiducial_img
from .annotation import Annotator
from .circles import (
    Circle,
    check_circle_contains_circle,
    filter_circles_reject_outliers_by_distance,
    filter_circles_remove_similar_keep_smallest,
    find_circles_with_known_diameter,
    group_circles_by_overlap,
    sort_circles_largest_first,
)


def test_find_circles_with_known_diameter():
    src = load_fiducial_img()
    camera = create_top_camera_transform(src)

    diameter_mm = 1.0
    diameter_px = camera.to_px(diameter_mm)

    circles_px = find_circles_with_known_diameter(
        src,
        diameter=diameter_px,
        margin=0.1,
    )

    circles_mm = camera.all_to_mm(circles_px)

    assert len(circles_mm) == 1
    assert circles_mm[0].image.x == pytest.approx(src.width / 2, 1e-1)
    assert circles_mm[0].image.y == pytest.approx(src.height / 2, 1e-1)
    assert circles_mm[0].image.r == pytest.approx(75 / 2, 1e-1)
    assert circles_mm[0].world.x == pytest.approx(0, 1e-1, 1e-1)
    assert circles_mm[0].world.y == pytest.approx(0, 1e-1, 1e-1)
    assert circles_mm[0].world.r == pytest.approx(1 / 2, 1e-1)


def test_annotate_world_space_circles():
    src = load_fiducial_img()
    camera = create_top_camera_transform(src)

    circles = [
        camera.to_world(Circle((src.width / 2, src.height / 2, camera.pixels_per_mm * 1))),
        camera.to_world(Circle((src.width / 2, src.height / 2, camera.pixels_per_mm * 2.5))),
    ]

    ann = Annotator(src)
    ann.annotate(camera)
    ann.annotate(circles)

    assert_images("auto", ann)


def test_filter_circles_remove_similar_keep_smallest():
    circles = [
        # Centered, completely concentric circles.
        # group 1
        (0, 0, 1),  # kept
        (0, 0, 1.1),  # removed
        # group 2
        (0, 0, 10),  # kept
        # group 3
        (0, 0, 99.9),  # kept
        (0, 0, 100),  # removed
        (0, 0, 100.1),  # removed
    ]

    results = filter_circles_remove_similar_keep_smallest(circles=circles)

    # Should keep the smallest circle in each "group" and sort them in descending size.
    assert results == [
        (0, 0, 99.9),
        (0, 0, 10),
        (0, 0, 1),
    ]

    circles = [
        # Two distinct groups of circles with position variance.
        # group 1
        (0.1, 0.1, 1),  # kept
        (-0.1, 0.1, 1.1),  # removed
        # group 2
        (100, 100, 99.9),  # kept
        (100.9, 100, 100),  # removed
        (99.9, 99.5, 100.1),  # removed
    ]

    results = filter_circles_remove_similar_keep_smallest(circles=circles)
    assert results == [
        (100, 100, 99.9),
        (0.1, 0.1, 1),
    ]


def test_filter_circles_reject_outliers_by_distance():
    # In group, all should be kept
    in_group = [
        (0, 0, 1),
        (1, 1, 1),
        (-1, -1, 1),
        (1, -1, 1),
    ]

    # Out group, all should be removed
    out_group = [(100, 100, 1), (-100, -100, 1)]

    # Basic check - does it reject the two real outliers?
    circles = in_group + out_group
    results = filter_circles_reject_outliers_by_distance(circles, max_distance=10)
    assert results == in_group

    # Degenerate case - does it handle the case where there are no real outliers?
    circles = in_group
    results = filter_circles_reject_outliers_by_distance(circles, max_distance=10)
    assert results == in_group


def test_sort_circles_largest_first():
    sorted_circles = [
        (0, 0, 10),
        (0, 0, 8),
        (0, 0, 4),
        (0, 0, 1),
        (0, 0, 0),
    ]

    shuffled_circles = random.sample(sorted_circles, k=len(sorted_circles))

    assert sorted_circles is not shuffled_circles

    assert sort_circles_largest_first(shuffled_circles) == sorted_circles


def test_check_circle_contains_circle():
    assert check_circle_contains_circle((0, 0, 10), (0, 0, 5)) is True
    assert check_circle_contains_circle((0, 0, 5), (0, 0, 10)) is False
    assert check_circle_contains_circle((0, 0, 10), (5, 0, 3)) is True


def test_group_circles_by_overlap():
    grouped_circles = [
        [
            (830, 548, 66),
            (828, 547, 39),
        ],
        [
            (641, 360, 64),
            (638, 360, 39),
        ],
        [
            (640, 548, 64),
            (639, 547, 39),
        ],
        [
            (831, 360, 64),
            (829, 359, 39),
        ],
    ]
    flattened = list(itertools.chain.from_iterable(grouped_circles))

    assert group_circles_by_overlap(flattened) == grouped_circles
