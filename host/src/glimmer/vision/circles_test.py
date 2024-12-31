# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from glimmer.common.testing import assert_images, resources

from .annotation import Annotator
from .camera_space import CameraSpace
from .circles import Circle, find_circles_with_known_diameter
from .image import VisionImage


def load_fiducial_img():
    return VisionImage.load(resources.resolve("fiducial.webp"))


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
