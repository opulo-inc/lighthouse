# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common.testing.image_diff import assert_images
from glimmer.vision import Annotator

from . import reference_data
from .board_pose import BoardPose
from .board_posed_placements import BoardPosedPlacements


def create_reference_board_posed_placements() -> BoardPosedPlacements:
    board_pose = reference_data.create_board_pose()
    return BoardPosedPlacements.create(
        board_pose=board_pose,
        placement_poses=reference_data.create_placement_poses(),
    )


def test_bbox():
    posed_placements = create_reference_board_posed_placements()
    bb = posed_placements.bbox(include_origin=False)
    assert bb.left == 5.7500
    assert bb.right == 69.2500
    assert bb.top == 5.0000
    assert bb.bottom == 70.0000


def test_bbox_include_origin():
    posed_placements = create_reference_board_posed_placements()
    bb = posed_placements.bbox(include_origin=True)
    assert bb.left == 0
    assert bb.right == 69.2500
    assert bb.top == 0
    assert bb.bottom == 70.0000


def test_world_bbox():
    posed_placements = BoardPosedPlacements.create(
        board_pose=BoardPose.create_from_position_and_rotation(
            position=(100, 100),
            rotation=90,
        ),
        placement_poses=reference_data.create_placement_poses(),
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


def test_draw_placements():
    ann = Annotator(reference_data.create_fiducial_image())
    ann.zoom(scale=0.2, center=(0, 0), space="camera")

    posed_placements = create_reference_board_posed_placements()

    posed_placements.draw_placements(annotator=ann)

    assert_images("auto", ann)


def test_draw_pose_and_bbox():
    ann = Annotator(reference_data.create_fiducial_image())
    ann.zoom(scale=0.05, center=(0, 0), space="camera")

    posed_placements = create_reference_board_posed_placements()

    posed_placements.draw_pose_and_bbox(annotator=ann)

    assert_images("auto", ann)


def test_draw():
    ann = Annotator(reference_data.create_fiducial_image())
    ann.zoom(scale=0.2, center=(0, 0), space="camera")

    posed_placements = create_reference_board_posed_placements()

    posed_placements.draw(annotator=ann)

    assert_images("auto", ann)


def test_create_visualization():
    posed_placements = BoardPosedPlacements.create(
        board_pose=BoardPose.create_from_position_and_rotation(
            position=(100, 100),
            rotation=120,
        ),
        placement_poses=reference_data.create_placement_poses(),
    )

    result = posed_placements.create_visualization()

    assert_images("auto", result)
