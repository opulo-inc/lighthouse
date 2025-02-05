# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common.math import Angle, Vec2D
from glimmer.vision.camera_pose import CameraPose

from .board_pose import BoardPose


def test_create_from_position_and_rotation():
    # Translation only, no rotation
    pose = BoardPose.create_from_position_and_rotation(
        position=Vec2D(100, 100),
    )

    assert pose.world_to_board(Vec2D(100, 100)) == (0, 0)
    assert pose.world_to_board(Vec2D(110, 110)) == (10, 10)

    # Rotation only, no translation.
    # Rotation is *counterclockwise*, matching KiCAD.
    # Visualization:
    # Board:                World (rotated 90 deg):
    #     ┌───────┐a         a'┌────┐
    #     │       │            │    │
    #    o└───────┘            │    │
    #                          └────┘o
    # Where `o` is the origin, a is (2, 1) and a' is (-1, 2)
    #

    pose = BoardPose.create_from_position_and_rotation(
        position=Vec2D(0, 0),
        rotation=Angle.from_degrees(90),
    )

    assert pose.board_to_world(Vec2D(2, 1)).is_close((-1, 2))
    assert pose.world_to_board(Vec2D(-1, 2)).is_close((2, 1))

    # Rotation and translation, translation should apply *first* then rotation.
    pose = BoardPose.create_from_position_and_rotation(
        position=Vec2D(100, 100),
        rotation=Angle.from_degrees(90),
    )

    # Origin should just be translated by 100, 100
    assert pose.world_to_board(Vec2D(100, 100)) == (0, 0)
    # Rotation should happen *after* translation.
    assert pose.world_to_board(Vec2D(100 - 1, 100 + 2)) == (2, 1)


def test_create_from_corresponding_points():
    # Visual representation of the coordinate spaces:
    #        world                      board
    #  (0, 100)     (100, 100)      (0, 10)      (10, 10)    # noqa: ERA001
    #     ┌─────────┐                   ┌─────────┐
    #     │         │                   │         │
    #     │         │                   │         │
    #     │         │                   │         │
    #     └─────────┘                   └─────────┘
    #  (0, 0)       (100, 0)         (0, 0)      (10, 0)  # noqa: ERA001
    #
    # The board origin is at (50, 50) in world space.

    world_points = [Vec2D(50, 50), Vec2D(50, 60), Vec2D(60, 60), Vec2D(60, 50)]
    board_points = [Vec2D(0, 0), Vec2D(0, 10), Vec2D(10, 10), Vec2D(10, 0)]

    pose = BoardPose.create_from_corresponding_points(
        world_points=world_points,
        board_points=board_points,
    )

    for world, board in zip(world_points, board_points, strict=True):
        assert pose.world_to_board(world).is_close(board, rel=1e-07)
        assert pose.board_to_world(board).is_close(world, rel=1e-07)


def test_create_from_corresponding_points_rotated():
    # Like the previous test, but the board is rotated 90 deg.
    # Visual representation of the coordinate spaces:
    #        world                      board
    #  (0, 100)     (100, 100)      (10, 10)      (10, 0)    # noqa: ERA001
    #     ┌─────────┐                   ┌─────────┐
    #     │         │                   │         │
    #     │         │                   │         │
    #     │         │                   │         │
    #     └─────────┘                   └─────────┘
    #  (0, 0)       (100, 0)         (0, 10)      (0, 0)  # noqa: ERA001
    #
    # The board origin is at (50, 50) in world space.

    world_points = [Vec2D(50, 50), Vec2D(50, 60), Vec2D(60, 60), Vec2D(60, 50)]
    board_points = [Vec2D(0, 10), Vec2D(10, 10), Vec2D(10, 0), Vec2D(0, 0)]

    pose = BoardPose.create_from_corresponding_points(
        world_points=world_points,
        board_points=board_points,
    )

    for world, board in zip(world_points, board_points, strict=True):
        assert pose.world_to_board(world).is_close(board, rel=1e-07)
        assert pose.board_to_world(board).is_close(world, rel=1e-07)

    assert pose.rotation.degrees == 90


def test_board_to_image_transform():
    # Creates a board located at (100, 100) and puts the camera right over that point. This means that (100, 100)
    # should correspond to the center of the image.
    pose = BoardPose.create_from_position_and_rotation(position=Vec2D(100, 100))
    camera = CameraPose.create_from_known_properties(
        position=Vec2D(100, 100),
        image_size=(1280, 720),
        pixels_per_mm=10,
    )

    b2i = pose.board_to_image_transform(camera)
    assert b2i.forward.map_point(0, 0) == camera.image_center
