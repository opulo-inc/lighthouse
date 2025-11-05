# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import numpy as np
import pytest

from glimmer.common import resources

from .camera_pose import CameraPose
from .vec2 import Vec2


def test_repr_str():
    pose = CameraPose.create_from_known_properties(
        position=Vec2(100, 100),
        image_size=(1280, 720),
        pixels_per_mm=20,
    )

    assert repr(pose).startswith("CameraPose(position=(100, 100), image_size=(1280, 720), pixels_per_mm=20.0")
    assert str(pose) == repr(pose)


def test_passthrough():
    pose = CameraPose.create_passthrough(image_size=(1280, 720))

    assert pose.image_size == (1280, 720)
    assert pose.image_center == (640, 360)
    assert pose.pixels_per_mm == 1
    assert pose.position == Vec2(640, 360)
    assert not pose.is_y_flipped

    # Image <-> World transforms should be the same.
    assert pose.world_to_image((100, 100)) == (100, 100)
    assert pose.image_to_world((100, 100)) == (100, 100)
    assert pose.mm_to_px(42) == 42
    assert pose.px_to_mm(42) == 42


def test_create_from_known_properties():
    pose = CameraPose.create_from_known_properties(
        position=Vec2(100, 100),
        image_size=(1280, 720),
        pixels_per_mm=20,
    )

    assert pose.image_size == (1280, 720)
    assert pose.image_center == (640, 360)
    assert pose.pixels_per_mm == 20
    assert pose.position == Vec2(100, 100)
    assert pose.is_y_flipped

    # Check mapping points from camera -> image. These should be the same regardless of camera position.
    assert pose.camera_to_image((0, 0)) == (640, 360)
    assert pose.camera_to_image((0, 0)) == pose.image_center
    assert pose.image_to_camera((640, 360)) == (0, 0)
    assert pose.mm_to_px(1) == 20
    assert pose.camera.reverse.map_radius(20) == 1

    # Check that y and x move in the correct direction in each space. Y is up in camera space, but down in image space.
    assert pose.camera_to_image((1, 1)) == pose.image_center + Vec2(20, -20)
    assert pose.camera_to_image((-1, -1)) == pose.image_center + Vec2(-20, 20)
    assert pose.image_to_camera(pose.image_center + Vec2(20, -20)) == (1, 1)
    assert pose.image_to_camera(pose.image_center + Vec2(-20, 20)) == (-1, -1)

    # Check mapping from world -> camera, these are dependent on the position.
    assert pose.world_to_camera((100, 100)) == (0, 0)
    assert pose.camera_to_world((0, 0)) == (100, 100)
    assert pose.world_to_camera((100, 100)) == (0, 0)
    assert pose.camera_to_world((0, 0)) == (100, 100)

    # Finally, check mapping from world -> image.
    assert pose.world_to_image((100, 100)) == (640, 360)
    assert pose.image_to_world((640, 360)) == (100, 100)


def test_create_from_corresponding_points():
    # Visual representation of the coordinate spaces:
    #        world                camera               image
    #  (0, 1)    (1, 1)   (-0.5, 0.5) (0.5, 0.5)    (0, 0)   (640, 0)
    #     ┌─────────┐          ┌─────────┐           ┌─────────┐
    #     │         │          │         │           │         │
    #     │         │          │    x    │           │         │
    #     │         │          │         │           │         │
    #     └─────────┘          └─────────┘           └─────────┘
    #  (0, 0)    (1, 0)  (-0.5, -0.5) (0.5, -0.5)   (0, 640)  (640, 640)
    #
    world_points = [(0, 1), (0, 0), (1, 0), (1, 1)]
    camera_points = [(-0.5, 0.5), (-0.5, -0.5), (0.5, -0.5), (0.5, 0.5)]
    image_points = [(0, 0), (0, 640), (640, 640), (640, 0)]

    pose = CameraPose.create_from_corresponding_points(
        world_points=world_points,
        image_points=image_points,
        image_size=(640, 640),
    )

    assert pose.image_center == (320, 320)
    assert pose.position == (0.5, 0.5)

    assert pose.pixels_per_mm == 640

    for world, camera, image in zip(world_points, camera_points, image_points, strict=True):
        assert pose.world_to_image(world).is_close(image, rel=1e-07)
        assert pose.image_to_world(image).is_close(world, rel=1e-07)
        assert pose.world_to_camera(world).is_close(camera, rel=1e-07)
        assert pose.camera_to_world(camera).is_close(world, rel=1e-07)
        assert pose.camera_to_image(camera).is_close(image, rel=1e-07)
        assert pose.image_to_camera(image).is_close(camera, rel=1e-07)


def test_create_from_corresponding_points_with_world_translation():
    # This coordinate space is the same as for test_create_from_corresponding_points, but offset by (100, 100).
    world_points = [(0, 1), (0, 0), (1, 0), (1, 1)]
    camera_points = [(-0.5, 0.5), (-0.5, -0.5), (0.5, -0.5), (0.5, 0.5)]
    image_points = [(0, 0), (0, 640), (640, 640), (640, 0)]

    world_points = [Vec2(100, 100) + v for v in world_points]

    pose = CameraPose.create_from_corresponding_points(
        world_points=world_points,
        image_points=image_points,
        image_size=(640, 640),
    )

    assert pose.pixels_per_mm == 640

    # Test world -> camera
    for camera, world in zip(camera_points, world_points, strict=True):
        assert pose.camera_to_world(camera).is_close(world, rel=1e-07)
        assert pose.world_to_camera(world).is_close(camera, rel=1e-07)

    # Test world -> image
    for world, image in zip(world_points, image_points, strict=True):
        assert pose.world_to_image(world).is_close(image, rel=1e-07)
        assert pose.image_to_world(image).is_close(world, rel=1e-07)

    # Test camera -> image
    for camera, image in zip(camera_points, image_points, strict=True):
        assert pose.camera_to_image(camera).is_close(image, rel=1e-07)
        assert pose.image_to_camera(image).is_close(camera, rel=1e-07)

    # Test world -> image
    for world, image in zip(world_points, image_points, strict=True):
        assert pose.world_to_image(world).is_close(image, rel=1e-07)
        assert pose.image_to_world(image).is_close(world, rel=1e-07)


def test_create_from_corresponding_points_with_known_dataset():
    tomldata = resources.read_toml("v3/bottom-camera/nozzles/n045/dataset.toml")
    known_pose = CameraPose.create_from_tomldata(tomldata)

    world_points = [Vec2(*entry["mm"][:2]) for entry in tomldata["images"]]
    image_points = [Vec2(*entry["px"][:2]) for entry in tomldata["images"]]

    pose = CameraPose.create_from_corresponding_points(
        world_points=world_points,
        image_points=image_points,
        image_size=(1280, 720),
    )

    assert pose.pixels_per_mm == pytest.approx(known_pose.pixels_per_mm, rel=1e-2)
    assert pose.position.is_close(known_pose.position, rel=1e-3)

    for world, image in zip(world_points, image_points, strict=True):
        assert pose.world_to_image(world).is_close(image, rel=1e-2)
        assert pose.image_to_world(image).is_close(world, rel=1e-2)


def test_with_position():
    position = Vec2(42, 24)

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
    assert created_using_with_position.world_camera.forward == created_with_position.world_camera.forward


def test_cropped_centered():
    pose0 = CameraPose.create_from_known_properties(
        position=(200, 300),
        image_size=(1000, 1000),
        pixels_per_mm=10,
        flip_y=True,
    )

    pose1 = pose0.crop_xywh(450, 450, 100, 100)
    assert pose1.image_size == (100, 100)
    assert pose1.image_center == (50, 50)
    assert pose1.position == pose0.position
    assert pose1.pixels_per_mm == pose0.pixels_per_mm

    # Image centers should line up in both world and camera space
    assert pose1.image_to_world(pose1.image_center) == pose0.image_to_world(pose0.image_center)
    assert pose1.image_to_camera(pose1.image_center) == pose0.image_to_camera(pose0.image_center)

    # The corners of the cropped space should line up with the bounding box in the parent space
    assert pose1.image_to_camera((0, 0)) == pose0.image_to_camera((450, 450))
    assert pose1.image_to_camera((100, 100)) == pose0.image_to_camera((450 + 100, 450 + 100))


def test_cropped_top_left():
    pose0 = CameraPose.create_from_known_properties(
        position=(200, 300),
        image_size=(1000, 1000),
        pixels_per_mm=10,
        flip_y=True,
    )

    pose1 = pose0.crop_xywh(0, 0, 100, 100)
    assert pose1.image_size == (100, 100)
    assert pose1.image_center == (50, 50)
    assert pose1.position == pose0.position
    assert pose1.pixels_per_mm == pose0.pixels_per_mm

    # For the top-left case, all image, camera, and world space coordinates should match exactly.
    for x, y in np.linspace([0, 0], [100, 100]):  # pyright: ignore[reportGeneralTypeIssues]
        assert pose1.image_to_camera((x, y)) == pose0.image_to_camera((x, y))
        assert pose1.image_to_world((x, y)) == pose0.image_to_world((x, y))

    # In fact, the camera matrix should be identical
    assert pose1.camera.forward == pose0.camera.forward

    # And so should the world matrix
    assert pose1.world.forward == pose0.world.forward


def test_cropped_arbitrary():
    pose0 = CameraPose.create_from_known_properties(
        position=(200, 300),
        image_size=(1000, 1000),
        pixels_per_mm=10,
        flip_y=True,
    )

    pose1 = pose0.crop_xywh(100, 100, 100, 100)
    assert pose1.image_size == (100, 100)
    assert pose1.image_center == (50, 50)
    assert pose1.position == pose0.position
    assert pose1.pixels_per_mm == pose0.pixels_per_mm

    # Check corners

    assert pose1.image_to_world((0, 0)) == pose0.image_to_world((100, 100))
    assert pose1.image_to_camera((0, 0)) == pose0.image_to_camera((100, 100))
    assert pose1.image_to_world((100, 100)) == pose0.image_to_world((200, 200))
    assert pose1.image_to_camera((100, 100)) == pose0.image_to_camera((200, 200))


def test_crop_twice():
    pose0 = CameraPose.create_from_known_properties(
        position=(200, 300),
        image_size=(1000, 1000),
        pixels_per_mm=10,
        flip_y=True,
    )
    # Top-left of full view
    pose1 = pose0.crop_xywh(0, 0, 100, 100)
    # Bottom-right of the top-left part
    pose2 = pose1.crop_xywh(50, 50, 50, 50)

    # All should have the same position and ppmm
    assert pose0.position == pose1.position == pose2.position
    assert pose0.pixels_per_mm == pose1.pixels_per_mm == pose2.pixels_per_mm

    assert pose1.image_center == (50, 50)
    assert pose2.image_center == (25, 25)

    # Check corners for the second cropped pose
    assert pose2.image_to_camera((0, 0)) == pose0.image_to_camera((50, 50))
    assert pose2.image_to_world((0, 0)) == pose0.image_to_world((50, 50))
    assert pose2.image_to_camera((50, 50)) == pose0.image_to_camera((100, 100))
    assert pose2.image_to_world((50, 50)) == pose0.image_to_world((100, 100))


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
    assert camera.is_y_flipped

    assert camera.to_tomldata() == dict(
        position=[100, 200],
        image_size=[1280, 720],
        pixels_per_mm=100,
        flip_y=True,
    )
