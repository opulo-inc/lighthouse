# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common import resources
from glimmer.common.math import Angle, Vec2D
from glimmer.common.math.matrix3 import Matrix3
from glimmer.common.testing.image_diff import assert_images
from glimmer.vision.annotation import Annotator
from glimmer.vision.camera_pose import CameraPose
from glimmer.vision.image import VisionImage
from glimmer.vision.spatial_transform import SpatialTransform

from .board_pose import BoardPose


def test_create_from_position_and_rotation():
    # Translation only, no rotation
    pose = BoardPose.create_from_position_and_rotation(
        position=Vec2D(100, 100),
    )

    assert pose.world_to_board(Vec2D(100, 100)) == (0, 0)
    assert pose.world_to_board(Vec2D(110, 110)) == (10, 10)

    # Rotation only, no translation
    # Visualization:
    # Board:                World (rotated 90 deg):
    #     ┌───────┐a          o┌────┐
    #     │       │            │    │
    #    o└───────┘            │    │
    #                          └────┘a'
    # Where `o` is the origin, a is (2, 1) and a' is (1, -2)
    #

    pose = BoardPose.create_from_position_and_rotation(
        position=Vec2D(0, 0),
        rotation=Angle.from_degrees(90),
    )

    assert pose.board_to_world(Vec2D(2, 1)).is_close((1, -2))
    assert pose.world_to_board(Vec2D(1, -2)).is_close((2, 1))

    # Rotation and translation, translation should apply *first* then rotation.
    pose = BoardPose.create_from_position_and_rotation(
        position=Vec2D(100, 100),
        rotation=Angle.from_degrees(90),
    )

    # Origin should just be translated by 100, 100
    assert pose.world_to_board(Vec2D(100, 100)) == (0, 0)
    # Rotation should happen *after* translation.
    assert pose.world_to_board(Vec2D(100 + 1, 100 - 2)) == (2, 1)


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


def make_reference_board_pose():
    """A "real" board pose taken from an FTP board.

    | Ref    | Board location       | World location |
    |--------|----------------------|----------------------------------------|
    | FID1   | 62.5, 5.0            | 392.6531779939056, 230.00601113438037  |
    | FID2   | 12.5, 70.0           | 344.0139989795349, 295.70628550237035  |
    | FID3   | 62.5, 70.0           | 394.0349752982979, 294.93364914219643  |
    """
    return BoardPose(
        world=SpatialTransform.create(
            forward=Matrix3(
                (
                    0.9992523759785175,
                    -0.02126632492691416,
                    -324.9682281987607,
                    0.015458536161344034,
                    1.000785435701434,
                    -231.25651008836792,
                    0.0,
                    0.0,
                    1.0,
                )
            )
        )
    )


def make_reference_camera_pose(location: Vec2D):
    return CameraPose.create_from_camera_matrix(
        camera_matrix=Matrix3(elements=(76.8, 0, 640, 0, -76.8, 360, 0, 0, 1)),
        position=location,
        image_size=(1280, 720),
    )


def test_annotate_placement():
    img = VisionImage.load(resources.path("v3/top-camera/ftp/fid-1-x-392.655-y-229.996.webp"))
    camera_pose = make_reference_camera_pose(Vec2D(392.655, 229.996))
    board_pose = make_reference_board_pose()

    ann = Annotator(img)
    ann.annotate(camera_pose)

    board_pose.annotate_placement(
        location=Vec2D(62.5000, 5.0000),
        rotation_deg=45,
        annotator=ann,
        camera_pose=camera_pose,
        crosshair_color="#0fc",
        label="FID1\n(62.5, 5.0)",
    )

    assert_images("auto", ann)
