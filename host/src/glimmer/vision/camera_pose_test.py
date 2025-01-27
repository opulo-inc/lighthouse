# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from glimmer.common import canvas2d, resources
from glimmer.common.math import Matrix3
from glimmer.common.math.vec2d import Vec2D
from glimmer.common.testing import assert_images

from .annotation import Annotator, SupportsAnnotate
from .camera_pose import CameraPose


def test_passthrough():
    camera = CameraPose.create_passthrough(image_size=(1280, 720))

    assert camera.image_size == (1280, 720)
    assert camera.image_center == (640, 360)
    assert camera.pixels_per_mm == 1
    assert camera.position == Vec2D(0, 0)
    assert camera.camera.forward == Matrix3.make_identity()
    assert camera.camera.forward.map_radius(42) == 42
    assert camera.camera.reverse.map_radius(42) == 42
    assert camera.camera.forward.map_point(Vec2D(100, 100)) == (100, 100)
    assert camera.camera.reverse.map_point(Vec2D(100, 100)) == (100, 100)


def test_create_from_known_properties():
    camera = CameraPose.create_from_known_properties(
        position=Vec2D(100, 100),
        image_size=(1280, 720),
        pixels_per_mm=20,
    )

    assert camera.image_size == (1280, 720)
    assert camera.image_center == (640, 360)
    assert camera.pixels_per_mm == 20
    assert camera.position == Vec2D(100, 100)

    # Check mapping points from camera -> image. These should be the same regardless of camera position.
    assert camera.camera.forward.map_point(Vec2D(0, 0)) == (640, 360)
    assert camera.camera.reverse.map_point(Vec2D(640, 360)) == (0, 0)
    assert camera.camera.forward.map_radius(1) == 20
    assert camera.camera.reverse.map_radius(20) == 1
    assert camera.camera_to_image(Vec2D(0, 0)) == (640, 360)
    assert camera.image_to_camera(Vec2D(640, 360)) == (0, 0)

    # Check that y and x move in the correct direction in each space. Y is up in camera space, but down in image space.
    assert camera.camera.forward.map_point(Vec2D(1, 1)) == (660, 340)
    assert camera.camera.forward.map_point(Vec2D(-1, -1)) == (620, 380)
    assert camera.camera.reverse.map_point(Vec2D(660, 340)) == (1, 1)
    assert camera.camera.reverse.map_point(Vec2D(620, 380)) == (-1, -1)

    # Check mapping from world -> camera, these are dependent on the position.
    assert camera.world.forward.map_point(100, 100) == (0, 0)
    assert camera.world.reverse.map_point(0, 0) == (100, 100)
    assert camera.world_to_camera(Vec2D(100, 100)) == (0, 0)
    assert camera.camera_to_world(Vec2D(0, 0)) == (100, 100)

    # Finally, check mapping from world -> image.
    assert camera.world_camera.forward.map_point(100, 100) == (640, 360)
    assert camera.world_camera.reverse.map_point(640, 360) == (100, 100)
    assert camera.world_to_image(Vec2D(100, 100)) == (640, 360)
    assert camera.image_to_world(Vec2D(640, 360)) == (100, 100)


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

    camera = CameraPose.create_from_corresponding_points(
        world_points=world_points,
        image_points=image_points,
        image_size=(1280, 720),
    )

    assert camera.pixels_per_mm == 480

    for world, image in zip(world_points, image_points, strict=True):
        assert camera.camera.forward.map_point(world).is_close(image, rel=1e-07)
        assert camera.camera.reverse.map_point(image).is_close(world, rel=1e-07)

    assert camera.world.forward.is_identity()


def test_create_from_corresponding_points_with_world_translation():
    # This coordinate space is the same as for test_create_from_corresponding_points, but offset by (100, 100).
    local_points = [Vec2D(-1, 1), Vec2D(-1, -1), Vec2D(1, -1), Vec2D(1, 1)]
    world_points = [Vec2D(100, 100) + v for v in local_points]
    image_points = [Vec2D(0, 0), Vec2D(0, 720), Vec2D(1280, 720), Vec2D(1280, 0)]

    camera = CameraPose.create_from_corresponding_points(
        world_points=world_points,
        image_points=image_points,
        image_size=(1280, 720),
    )

    assert camera.pixels_per_mm == 480

    # Using local should work the exact same way regardless of if the camera has a world offset.
    for world, image in zip(local_points, image_points, strict=True):
        assert camera.camera.forward.map_point(world).is_close(image, rel=1e-07)
        assert camera.camera.reverse.map_point(image).is_close(world, rel=1e-07)

    # Using local should work the exact same way regardless of if the camera has a world offset.
    for world, image in zip(world_points, image_points, strict=True):
        assert camera.world_camera.forward.map_point(world).is_close(image, rel=1e-07)
        assert camera.world_camera.reverse.map_point(image).is_close(world, rel=1e-07)


def test_create_from_corresponding_points_with_known_dataset():
    tomldata = resources.read_toml("v3/bottom-camera/nozzles/n045/dataset.toml")
    known_camera = CameraPose.create_from_known_properties(
        position=Vec2D(*tomldata["camera"]["world_location"]),
        image_size=tuple(tomldata["camera"]["image_size"]),
        pixels_per_mm=tomldata["camera"]["pixels_per_mm"],
        flip_y=tomldata["camera"]["flip_y"],
    )

    world_points = [Vec2D(*entry["mm"][:2]) for entry in tomldata["images"]]
    image_points = [Vec2D(*entry["px"][:2]) for entry in tomldata["images"]]

    camera = CameraPose.create_from_corresponding_points(
        world_points=world_points,
        image_points=image_points,
        image_size=(1280, 720),
    )

    assert camera.pixels_per_mm == pytest.approx(known_camera.pixels_per_mm, rel=1e-2)
    assert camera.position.is_close(known_camera.position, rel=1e-2)

    for world, image in zip(world_points, image_points, strict=True):
        assert camera.world_camera.forward.map_point(world).is_close(image, rel=1e-02)
        assert camera.world_camera.reverse.map_point(image).is_close(world, rel=1e-02)


def test_with_position():
    tomldata = resources.read_toml("v3/bottom-camera/nozzles/n045/dataset.toml")
    position = Vec2D(*tomldata["camera"]["world_location"])
    created_without_position = CameraPose.create_from_known_properties(
        image_size=tuple(tomldata["camera"]["image_size"]),
        pixels_per_mm=tomldata["camera"]["pixels_per_mm"],
        flip_y=tomldata["camera"]["flip_y"],
    )
    created_with_position = CameraPose.create_from_known_properties(
        position=position,
        image_size=tuple(tomldata["camera"]["image_size"]),
        pixels_per_mm=tomldata["camera"]["pixels_per_mm"],
        flip_y=tomldata["camera"]["flip_y"],
    )

    assert created_without_position != created_with_position

    created_using_with_position = created_without_position.with_position(position)

    assert created_using_with_position == created_with_position
    assert created_using_with_position.position == position


def test_annotate():
    camera = CameraPose.create_from_known_properties(image_size=(100, 100), pixels_per_mm=10)
    assert isinstance(camera, SupportsAnnotate)

    img = canvas2d.ImageBitmap.create(100, 100, fill=(1, 1, 1, 1))
    ann = Annotator(img)
    ann.annotate(camera)

    assert_images("auto", ann)
