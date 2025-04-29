# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common.geometry import Angle, CameraPose, Vec2
from glimmer.common.testing.image_diff import assert_images
from glimmer.vision import Annotator

from ._test_helpers import (
    create_reference_board_pose,
    load_fid1_reference_image,
    load_reference_placements,
)
from .board_pose import BoardPose
from .placement_pose import PlacementPose


def test_placement_transforms():
    board_world_position = Vec2(50, 100)
    board_pose = BoardPose.create_from_position_and_rotation(
        position=board_world_position,
        rotation=0,
    )
    placements = load_reference_placements()
    fid1_placement = placements["FID1"]
    fid1_pose = PlacementPose(fid1_placement, board_pose=board_pose)
    placement_board_position = fid1_placement.position
    placement_world_position = board_world_position + placement_board_position
    placement_world_rotation = board_pose.rotation + Angle(degrees=fid1_placement.rotation)

    # Check the basics: does the basic, non-computed pose properties match up with our known values?
    assert fid1_placement.position == fid1_pose.position == placement_board_position, (
        "placement, pose, and known board position should match"
    )
    assert fid1_pose.board.forward.map_point(board_world_position) == (0, 0), (
        "the world -> board transform should translate by the known board position"
    )

    # Now check some of the computed properties against our expected values
    assert fid1_pose.world_position() == placement_world_position, (
        "calculated world position should match expected position"
    )
    assert fid1_pose.board_to_local(placement_board_position) == (0, 0), (
        "should translate by the known placement board position"
    )
    assert fid1_pose.world_to_local(placement_world_position) == (0, 0), (
        "world position should transform to local origin"
    )
    assert fid1_pose.world_rotation() == placement_world_rotation, (
        "calculated world rotation should match expected rotation"
    )


def test_placement_transforms_with_local_rotation():
    # Test transforms with the placement rotated. Placement rotations shouldn't effect the *position* of the placement,
    # but should appear within the local spatial transform. This is needed to match footprints and draw orientation
    # markers correctly.

    board_world_position = Vec2(50, 100)
    board_pose = BoardPose.create_from_position_and_rotation(
        position=board_world_position,
        rotation=0,
    )
    placements = load_reference_placements()
    fid1_placement = placements["FID1"]
    fid1_placement.rotation = 90
    fid1_pose = PlacementPose(fid1_placement, board_pose=board_pose)
    placement_board_position = fid1_placement.position
    placement_world_position = board_world_position + placement_board_position

    assert fid1_pose.world_position().is_close(placement_world_position), (
        "world position should match expected position regardless of rotation"
    )
    assert fid1_pose.local_to_world((0, 0)).is_close(board_world_position + placement_board_position), (
        "local origin should map to expected world position regardless of rotation"
    )
    assert fid1_pose.local_to_world((1, 0)).is_close(board_world_position + placement_board_position + Vec2(0, 1)), (
        "local directional vector should rotate counterclockwise when transformed to world space"
    )
    assert fid1_pose.world_rotation().degrees == fid1_placement.rotation, (
        "world rotation should be the same as local rotation since the board has 0 rotation"
    )


def test_placement_transforms_with_board_rotation():
    # Test transforms with the board rotated, which should affect the world position of all placements.
    board_world_position = Vec2(50, 100)
    board_pose = BoardPose.create_from_position_and_rotation(
        position=board_world_position,
        rotation=90,
    )
    placements = load_reference_placements()
    fid1_placement = placements["FID1"]
    fid1_pose = PlacementPose(fid1_placement, board_pose=board_pose)
    placement_board_position = fid1_placement.position
    placement_world_position = board_world_position + Vec2(-placement_board_position.y, placement_board_position.x)

    # Check basics
    assert fid1_pose.board.forward.map_point(board_world_position) == (0, 0), (
        "world -> board should produce the same origin regardless of rotation"
    )
    assert fid1_pose.board_to_local(placement_board_position) == (0, 0), (
        "board -> local should translate by the known placement board position and be unaffected by board rotation"
    )

    # This is where board rotation comes into play. Note that board rotation is counterclockwise and y points down.
    assert fid1_pose.board.forward.map_point(board_world_position + Vec2(1, 1)) == (1, -1), (
        "world -> board should rotate points counterclockwise"
    )
    assert fid1_pose.world_position().is_close(placement_world_position), (
        "placement world position should match expected world position"
    )

    # Placement rotation should also apply. In this case, FID1's rotation is 0, so the direction vector should be
    # rotated with just the board's rotation.

    assert fid1_pose.local_to_world((0, 0)).is_close(placement_world_position), (
        "local origin should map to expected world position regardless of placement rotation"
    )
    assert fid1_pose.local_to_world((1, 0)).is_close(placement_world_position + Vec2(0, 1)), (
        "local directional vector should rotate counterclockwise when transformed to world space"
    )


def test_placement_transforms_with_combined_rotation():
    # Test transforms with the placement and board rotated.
    board_world_position = Vec2(50, 100)
    board_pose = BoardPose.create_from_position_and_rotation(
        position=board_world_position,
        rotation=90,
    )
    placements = load_reference_placements()
    fid1_placement = placements["FID1"]
    fid1_placement.rotation = 45

    fid1_pose = PlacementPose(fid1_placement, board_pose=board_pose)
    placement_board_position = fid1_placement.position

    # Check basics
    assert fid1_pose.board.forward.map_point(board_world_position) == (0, 0), (
        "world -> board should produce the same origin regardless of combined rotation"
    )
    assert fid1_pose.board_to_local(placement_board_position) == (0, 0), (
        "board -> local should translate by the known placement board position and be unaffected by combined rotation"
    )

    # Check combined world space rotation for the part
    assert fid1_pose.world_rotation().degrees == (90 + 45) == board_pose.rotation.degrees + fid1_placement.rotation, (
        "combined rotation should be the sum of the placement rotation and board rotation"
    )


def test_placement_to_image_transform():
    board_world_position = Vec2(50, 100)
    board_pose = BoardPose.create_from_position_and_rotation(
        position=board_world_position,
        rotation=0,
    )
    placements = load_reference_placements()
    fid1_placement = placements["FID1"]
    fid1_pose = PlacementPose(fid1_placement, board_pose=board_pose)

    # Create a camera pose centered on the placement
    camera_pose = CameraPose.create_from_known_properties(
        position=fid1_pose.world_position(),
        pixels_per_mm=10,
        image_size=(1280, 720),
    )

    p2i = fid1_pose.placement_to_image_transform(camera_pose)

    # Check basics - the camera should be centered over the placement.
    assert p2i.forward.map_point(0, 0) == camera_pose.image_center, "origin should map to image center"
    assert p2i.reverse.map_point(camera_pose.image_center) == (0, 0), "image center should map to origin"

    # Check that placement rotation works as expected. Origin should be the same, but anything offset should be
    # rotated counterclockwise according to the placement orientation.
    fid1_placement.rotation = 90
    fid1_pose = PlacementPose(fid1_placement, board_pose=board_pose)

    p2i = fid1_pose.placement_to_image_transform(camera_pose)

    assert p2i.forward.map_point(0, 0).is_close(camera_pose.image_center), (
        "origin should map to image center regardless of rotation"
    )
    assert p2i.forward.map_point(1, 0).is_close(camera_pose.image_center + Vec2(0, -10)), (
        "directional vector should be rotated counterclockwise in image space"
    )


def test_draw_placement():
    board_pose = create_reference_board_pose()
    placements = load_reference_placements()

    img = load_fid1_reference_image()
    ann = Annotator(img)

    fid1_placement = placements["FID1"]
    fid1_pose = PlacementPose(fid1_placement, board_pose=board_pose)
    fid1_pose.draw(
        annotator=ann,
        color="#0fc",
    )

    assert_images("auto", ann)


def test_draw_placement_rotated():
    board_pose = create_reference_board_pose()
    placements = load_reference_placements()

    img = load_fid1_reference_image()
    ann = Annotator(img)

    fid1_placement = placements["FID1"]
    fid1_placement.rotation = 90
    fid1_pose = PlacementPose(fid1_placement, board_pose=board_pose)
    fid1_pose.draw(
        annotator=ann,
        color="#0fc",
    )

    assert_images("auto", ann)
