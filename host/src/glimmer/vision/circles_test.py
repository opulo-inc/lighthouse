# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from glimmer.common import resources
from glimmer.common.testing import assert_images

from .annotation import Annotator
from .camera_space import CameraSpace
from .circles import (
    Circle,
    filter_circles_reject_outliers_by_distance,
    filter_circles_remove_similar_keep_smallest,
    find_circles_with_known_diameter,
)
from .image import VisionImage


def load_fiducial_img():
    return VisionImage.load(resources.path("v3/top-camera/misc/fiducial.webp"))


def create_camera(src: VisionImage):
    return CameraSpace.create_from_known_properties(
        image_size=(src.width, src.height),
        pixels_per_mm=76.80001966080503,
    )


def test_find_circles_with_known_diameter():
    src = load_fiducial_img()
    camera = create_camera(src)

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
    camera = create_camera(src)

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
