# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from glimmer.common import canvas2d, resources
from glimmer.common.math import Matrix3
from glimmer.common.math.vec2d import Vec2D
from glimmer.common.testing import assert_images

from .annotation import Annotator, SupportsAnnotate
from .camera_transform import CameraTransform, lowlevel_estimate_affine_2d


def test_passthrough():
    camera = CameraTransform.create_passthrough(image_size=(1280, 720))

    assert camera.matrix == Matrix3.identity()
    assert camera.image_size == (1280, 720)
    assert camera.image_center == (640, 360)
    assert camera.world_location == (640, 360)
    assert camera.pixels_per_mm == 1
    assert camera.to_world(42) == 42
    assert camera.to_image(42) == 42
    assert camera.to_world(Vec2D(100, 100)) == (100, 100)
    assert camera.to_image(Vec2D(100, 100)) == (100, 100)


def test_create_from_known_properties():
    camera = CameraTransform.create_from_known_properties(
        image_size=(1280, 720),
        pixels_per_mm=20,
    )

    print(camera.matrix, camera.world_location)
    assert camera.image_size == (1280, 720)
    assert camera.image_center == (640, 360)
    assert camera.world_location == pytest.approx((0, 0), abs=1e-6)
    assert camera.pixels_per_mm == 20
    assert camera.to_world(20) == 1
    assert camera.to_image(1) == 20
    assert camera.to_world(Vec2D(640, 360)) == pytest.approx((0, 0), abs=1e-6)
    assert camera.to_image(Vec2D(0, 0)) == (640, 360)

    # Check that y and x move in the correct direction in each space. Y is up in world space, but down in image space.
    assert camera.to_image(Vec2D(1, 1)) == (660, 340)
    assert camera.to_image(Vec2D(-1, -1)) == (620, 380)
    assert camera.to_world(Vec2D(660, 340)) == pytest.approx((1, 1), abs=1e-6)
    assert camera.to_world(Vec2D(620, 380)) == pytest.approx((-1, -1), abs=1e-6)


def test_create_from_corresponding_points():
    # Visual representation of the coordinate spaces:
    #        world                      image
    #  (-1, 1)     (1, 1)        (0, 0)      (1280, 0)    # noqa: ERA001
    #     ┌─────────┐               ┌─────────┐
    #     │         │               │         │
    #     │         │               │         │
    #     │         │               │         │
    #     └─────────┘               └─────────┘
    #  (-1, -1)    (1, -1)       (0, 720)    (1280, 720)  # noqa: ERA001
    #
    world_points = [Vec2D(-1, 1), Vec2D(-1, -1), Vec2D(1, -1), Vec2D(1, 1)]
    image_points = [Vec2D(0, 0), Vec2D(0, 720), Vec2D(1280, 720), Vec2D(1280, 0)]

    camera = CameraTransform.create_from_corresponding_points(
        world_points=world_points, image_points=image_points, image_size=(1280, 720)
    )

    for world, image in zip(world_points, image_points, strict=True):
        assert camera.to_image(world).is_close(image, rel=1e-07)
        assert camera.to_world(image).is_close(world, rel=1e-07)

    assert camera.world_location.is_close((0, 0), rel=1e-07, abs=1e-07)


def test_create_from_corresponding_points_with_known_dataset():
    tomldata = resources.read_toml("v3/bottom-camera/nozzles/n045/dataset.toml")
    known_camera = CameraTransform.create_from_known_properties(
        image_size=tuple(tomldata["camera"]["image_size"]),
        world_location=Vec2D(*tomldata["camera"]["world_location"]),
        pixels_per_mm=tomldata["camera"]["pixels_per_mm"],
        flip_y=tomldata["camera"]["flip_y"],
    )

    world_points = [Vec2D(*entry["mm"][:2]) for entry in tomldata["images"]]
    image_points = [Vec2D(*entry["px"][:2]) for entry in tomldata["images"]]

    camera = CameraTransform.create_from_corresponding_points(
        world_points=world_points, image_points=image_points, image_size=(1280, 720)
    )

    assert camera.pixels_per_mm == pytest.approx(known_camera.pixels_per_mm, rel=1e-2)
    assert camera.world_location.is_close(known_camera.world_location, rel=1e-2)

    for world, image in zip(world_points, image_points, strict=True):
        assert camera.to_image(world).is_close(image, rel=1e-02)
        assert camera.to_world(image).is_close(world, rel=1e-02)


def test_create_centered():
    camera = CameraTransform.create_from_known_properties(
        image_size=(1280, 720),
        pixels_per_mm=20,
        world_location=Vec2D(101, -212),
        flip_y=True,
    )

    centered = camera.create_centered()

    assert centered.world_location.is_close((0, 0), 1e-7, 1e-6)
    assert centered.pixels_per_mm == camera.pixels_per_mm
    assert centered.flip_y == camera.flip_y
    assert centered.image_size == camera.image_size
    assert centered.image_center == camera.image_center


def test_annotate():
    camera = CameraTransform.create_from_known_properties(image_size=(100, 100), pixels_per_mm=10)
    assert isinstance(camera, SupportsAnnotate)

    img = canvas2d.ImageBitmap.create(100, 100, fill=(1, 1, 1, 1))
    ann = Annotator(img)
    ann.annotate(camera)

    assert_images("auto", ann)


def test_lowlevel_estimate_affine_2d():
    # Visual representation of the coordinate spaces:
    #        world                      image
    #  (-1, 1)     (1, 1)        (0, 0)      (1280, 0)    # noqa: ERA001
    #     ┌─────────┐               ┌─────────┐
    #     │         │               │         │
    #     │         │               │         │
    #     │         │               │         │
    #     └─────────┘               └─────────┘
    #  (-1, -1)    (1, -1)       (0, 720)    (1280, 720)  # noqa: ERA001
    #
    world_points = [Vec2D(-1, 1), Vec2D(-1, -1), Vec2D(1, -1), Vec2D(1, 1)]
    image_points = [Vec2D(0, 0), Vec2D(0, 720), Vec2D(1280, 720), Vec2D(1280, 0)]

    matrix = lowlevel_estimate_affine_2d(world_points, image_points)

    for world, image in zip(world_points, image_points, strict=True):
        assert matrix @ world == image
