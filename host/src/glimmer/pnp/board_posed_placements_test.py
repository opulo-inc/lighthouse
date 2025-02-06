# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common import resources
from glimmer.common.math import Angle, Matrix3, Vec2D
from glimmer.common.testing.image_diff import assert_images
from glimmer.vision.annotation import Annotator
from glimmer.vision.camera_pose import CameraPose
from glimmer.vision.image import VisionImage
from glimmer.vision.spatial_transform import SpatialTransform

from .board_pose import BoardPose
from .board_posed_placements import BoardPosedPlacements
from .placement_info import load_placement_file


def load_reference_placements():
    return load_placement_file(resources.datasets_path("placement-data/ftp-top.pos"))


def make_reference_board_pose():
    """A "real" board pose taken from an FTP board.

    | Ref    | Board position       | World position                         |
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


def make_reference_camera_pose(position: Vec2D | None = None):
    if position is None:
        position = Vec2D(392.655, 229.996)
    return CameraPose.create_from_camera_matrix(
        camera_matrix=Matrix3(elements=(76.8, 0, 640, 0, -76.8, 360, 0, 0, 1)),
        position=position,
        image_size=(1280, 720),
    )


def load_fid1_reference_image():
    return VisionImage.load(
        resources.path("v3/top-camera/ftp/fid-1-x-392.655-y-229.996.webp"),
        camera_pose=make_reference_camera_pose(),
    )


def make_board_posed_placements():
    return BoardPosedPlacements(
        board_pose=make_reference_board_pose(),
        placements=load_reference_placements(),
    )


def test_bbox():
    posed_placements = make_board_posed_placements()
    bb = posed_placements.bbox(include_origin=False)
    assert bb.left == 5.7500
    assert bb.right == 69.2500
    assert bb.top == 5.0000
    assert bb.bottom == 70.0000


def test_bbox_include_origin():
    posed_placements = make_board_posed_placements()
    bb = posed_placements.bbox(include_origin=True)
    assert bb.left == 0
    assert bb.right == 69.2500
    assert bb.top == 0
    assert bb.bottom == 70.0000


def test_world_bbox():
    posed_placements = BoardPosedPlacements(
        board_pose=BoardPose.create_from_position_and_rotation(
            position=(100, 100),
            rotation=Angle.from_degrees(90),
        ),
        placements=load_reference_placements(),
    )
    bb = posed_placements.world_bbox(include_origin=False)
    # Board is translated by 100,100 and rotated 90 deg (counter-clockwise)
    # Visualization:
    # Board:                     World (rotated 90 deg):
    #          bottom                   right
    #        ┌───────┐                 ┌────┐
    #   left │       │ right    bottom │    │ top
    #        └───────┘                 │    │
    #           top                    └────┘
    #                                   left
    #
    assert bb.left == 100 - 70  # left is the "bottom"
    assert bb.right == 100 - 5  # right is the "top"
    assert bb.top == 100 + 5.7500  # top is the "left"
    assert bb.bottom == 100 + 69.2500  # bottom is the "right"


def test_placement_world_position():
    posed_placements = BoardPosedPlacements(
        board_pose=BoardPose.create_from_position_and_rotation(
            position=(100, 100),
            rotation=Angle.from_degrees(0),
        ),
        placements=load_reference_placements(),
    )

    assert posed_placements.placement_world_position("FID1") == (100 + 62.5, 100 + 5)


def test_draw_placement():
    img = load_fid1_reference_image()
    ann = Annotator(img)

    posed_placements = make_board_posed_placements()

    posed_placements.draw_placement(
        annotator=ann,
        placement="FID1",
        color="#0fc",
    )

    assert_images("auto", ann)


def test_draw_placements():
    img = load_fid1_reference_image()
    ann = Annotator(img)
    ann.zoom(scale=0.2, center=(0, 0), space="camera")

    posed_placements = make_board_posed_placements()

    posed_placements.draw_placements(annotator=ann)

    assert_images("auto", ann)


def test_draw_pose_and_bbox():
    img = load_fid1_reference_image()
    ann = Annotator(img)
    ann.zoom(scale=0.05, center=(0, 0), space="camera")

    posed_placements = make_board_posed_placements()

    posed_placements.draw_pose_and_bbox(annotator=ann)

    assert_images("auto", ann)


def test_draw():
    img = load_fid1_reference_image()
    ann = Annotator(img)
    ann.zoom(scale=0.2, center=(0, 0), space="camera")

    posed_placements = make_board_posed_placements()

    posed_placements.draw(annotator=ann)

    assert_images("auto", ann)


def test_create_visualization():
    posed_placements = BoardPosedPlacements(
        board_pose=BoardPose.create_from_position_and_rotation(
            position=(100, 100),
            rotation=Angle.from_degrees(120),
        ),
        placements=load_reference_placements(),
    )

    result = posed_placements.create_visualization()

    assert_images("auto", result)
