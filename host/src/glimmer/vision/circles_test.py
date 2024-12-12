# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from glimmer.common.math import Vec2D
from glimmer.common.testing import resources
from glimmer.common.testing.image_diff import assert_images

from .annotation import Annotator
from .camera_space import CameraSpace
from .circles import ImageSpaceCircle, WorldSpaceCircle, find_circles_with_known_diameter_mm
from .image import VisionImage


def load_fiducial_img():
    return VisionImage.load(resources.path("resources/fiducial.webp"))


def create_camera(src: VisionImage):
    return CameraSpace.create_from_known_properties(
        image_size=(src.width, src.height),
        pixels_per_mm=76.80001966080503,
    )


def test_find_circles_with_known_diameter_mm():
    src = load_fiducial_img()
    camera = create_camera(src)

    result = find_circles_with_known_diameter_mm(
        src,
        camera,
        diameter_mm=1.0,
        margin=0.1,
    )

    assert len(result) == 1
    assert result[0].image_space.location.x == pytest.approx(src.width / 2, 1e-1)
    assert result[0].image_space.location.y == pytest.approx(src.height / 2, 1e-1)
    assert result[0].image_space.diameter == pytest.approx(75, 1e-1)
    assert result[0].diameter == pytest.approx(1, 1e-1)
    assert result[0].location.x == pytest.approx(0, 1e-1, 1e-1)
    assert result[0].location.y == pytest.approx(0, 1e-1, 1e-1)


def test_annotate_world_space_circles():
    src = load_fiducial_img()
    camera = create_camera(src)

    circles = [
        WorldSpaceCircle.from_image_space(
            ImageSpaceCircle(location=Vec2D(src.width / 2, src.height / 2), diameter=1 * camera.pixels_per_mm), camera
        ),
        WorldSpaceCircle.from_image_space(
            ImageSpaceCircle(location=Vec2D(src.width / 2, src.height / 2), diameter=5 * camera.pixels_per_mm), camera
        ),
    ]

    ann = Annotator(src)
    ann.annotate(camera)
    ann.annotate(circles)

    assert_images("resources/fiducial-world-space-circles.webp", ann)
