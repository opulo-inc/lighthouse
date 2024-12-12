# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from glimmer.common import canvas2d
from glimmer.common.math import Matrix3
from glimmer.common.testing.image_diff import assert_images

from .annotation import Annotator, IHasAnnotate
from .camera_space import CameraSpace


def test_passthrough():
    camera = CameraSpace.create_passthrough(image_size=(1280, 720))

    assert camera.matrix == Matrix3.identity()
    assert camera.image_size == (1280, 720)
    assert camera.image_center == (640, 360)
    assert camera.world_location == (640, 360)
    assert camera.pixels_per_mm == 1
    assert camera.image_to_world(100, 100) == (100, 100)
    assert camera.world_to_image(100, 100) == (100, 100)
    assert camera.pixels_to_mm(42) == 42
    assert camera.mm_to_pixels(42) == 42


def test_create_from_known_properties():
    camera = CameraSpace.create_from_known_properties(
        image_size=(1280, 720),
        pixels_per_mm=20,
    )

    print(camera.matrix, camera.world_location)
    assert camera.image_size == (1280, 720)
    assert camera.image_center == (640, 360)
    assert camera.world_location == pytest.approx((0, 0), abs=1e-6)
    assert camera.pixels_per_mm == 20
    assert camera.pixels_to_mm(20) == 1
    assert camera.mm_to_pixels(1) == 20
    assert camera.image_to_world(640, 360) == pytest.approx((0, 0), abs=1e-6)
    assert camera.world_to_image(0, 0) == (640, 360)

    # Check that y and x move in the correct direction in each space. Y is up in world space, but down in image space.
    assert camera.world_to_image(1, 1) == (660, 340)
    assert camera.world_to_image(-1, -1) == (620, 380)
    assert camera.image_to_world(660, 340) == pytest.approx((1, 1), abs=1e-6)
    assert camera.image_to_world(620, 380) == pytest.approx((-1, -1), abs=1e-6)


def test_annotate():
    camera = CameraSpace.create_from_known_properties(image_size=(100, 100), pixels_per_mm=10)
    assert isinstance(camera, IHasAnnotate)

    img = canvas2d.ImageBitmap.create(100, 100, fill=(1, 1, 1, 1))
    ann = Annotator(img)
    ann.annotate(camera)

    assert_images("resources/camera-annotated.webp", ann)
