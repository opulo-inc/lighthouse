# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from glimmer.common import resources
from glimmer.common.geometry import Vec2D

from .camera_pose import CameraPose


def test_passthrough():
    camera = CameraPose.create_passthrough(image_size=(1280, 720))

    assert camera.image_size == (1280, 720)
    assert camera.image_center == (640, 360)
    assert camera.pixels_per_mm == 1
    assert camera.position == Vec2D(640, 360)
    assert not camera.is_y_fliped()
    assert camera.camera.forward.map_radius(42) == 42
    assert camera.camera.reverse.map_radius(42) == 42
    # Image <-> World transforms should be the same.
    assert camera.world_to_image((100, 100)) == (100, 100)
    assert camera.image_to_world((100, 100)) == (100, 100)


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
    assert camera.is_y_fliped()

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
    #  (-1, 1)     (1, 1)        (0, 0)      (1280, 0)
    #     ┌─────────┐               ┌─────────┐
    #     │         │               │         │
    #     │         │               │         │
    #     │         │               │         │
    #     └─────────┘               └─────────┘
    #  (-1, -1)    (1, -1)       (0, 720)    (1280, 720)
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
    known_camera = CameraPose.create_from_tomldata(tomldata)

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
    position = Vec2D(42, 24)

    created_without_position = CameraPose.create_from_known_properties(
        image_size=(1280, 720),
        pixels_per_mm=100,
        flip_y=True,
    )
    created_with_position = CameraPose.create_from_known_properties(
        position=position,
        image_size=(1280, 720),
        pixels_per_mm=100,
        flip_y=True,
    )

    assert created_without_position != created_with_position

    created_using_with_position = created_without_position.with_position(position)

    assert created_using_with_position == created_with_position
    assert created_using_with_position.position == position


def test_cropped():
    pose0 = CameraPose.create_from_known_properties(
        position=(200, 300),
        image_size=(1000, 1000),
        pixels_per_mm=10,
        flip_y=True,
    )

    # Easy case - cropping the top-left corner.
    pose1 = pose0.cropped_xywh(0, 0, 100, 100)
    assert pose1.image_size == (100, 100)
    assert pose1.image_center == (50, 50)
    assert pose1.image_to_camera((50, 50)) == (0, 0)
    assert pose1.camera_to_image((0, 0)) == (50, 50)
    assert pose1.position == pose0.image_to_world((50, 50))
    # These line up nicely for the top-left corner case
    assert pose1.image_to_world((0, 0)) == pose0.image_to_world((0, 0))
    assert pose1.image_to_world((50, 50)) == pose0.image_to_world((50, 50))
    assert pose1.image_to_world((100, 100)) == pose0.image_to_world((100, 100))

    # Harder case - cropping somewhere inside the image.
    pose2 = pose0.cropped_xywh(100, 100, 100, 100)
    assert pose2.image_size == (100, 100)
    assert pose2.image_center == (50, 50)
    assert pose2.image_to_camera((50, 50)) == (0, 0)
    assert pose2.position == pose0.image_to_world((150, 150))
    # Since the cropped viewport x, y is at (100, 100) in the original viewport, the cropped center (50, 50) should map
    # to the same point as uncropped (50, 50) + (100, 100).
    assert pose2.image_to_world((50, 50)) == pose0.image_to_world((150, 150))
    assert pose2.image_to_world((0, 0)) == pose0.image_to_world((100, 100))
    assert pose2.image_to_world((100, 100)) == pose0.image_to_world((200, 200))

    # Special case - centered crop
    pose3 = pose0.cropped_xywh(450, 450, 100, 100)
    assert pose3.image_size == (100, 100)
    assert pose3.image_center == (50, 50)
    assert pose3.image_to_camera((50, 50)) == (0, 0)
    assert pose3.image_to_world((0, 0)) == pose0.image_to_world((450, 450))
    assert pose3.image_to_world((50, 50)) == pose0.image_to_world((500, 500))
    assert pose3.image_to_world((100, 100)) == pose0.image_to_world((550, 550))
    assert pose3.position == pose0.position


def test_tomldata():
    camera = CameraPose.create_from_tomldata(
        tomldata=dict(
            position=[100, 200],
            image_size=[1280, 720],
            pixels_per_mm=100,
            flip_y=True,
        )
    )

    assert camera.position == (100, 200)
    assert camera.image_size == (1280, 720)
    assert camera.pixels_per_mm == 100
    assert camera.is_y_fliped()

    assert camera.to_tomldata() == dict(
        position=[100, 200],
        image_size=[1280, 720],
        pixels_per_mm=100,
        flip_y=True,
    )
