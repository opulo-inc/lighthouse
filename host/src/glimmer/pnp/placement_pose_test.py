# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common.geometry import Angle, AngleOrDegrees, CameraPose, Vec2
from glimmer.common.testing.image_diff import assert_images
from glimmer.vision import Annotator

from . import reference_data
from .board_pose import BoardPose
from .placement_pose import PlacementPose


def create_board_pose(rotation: AngleOrDegrees = 0) -> BoardPose:
    return BoardPose.create_from_position_and_rotation(
        position=Vec2(50, 100),
        rotation=rotation,
    )


def create_placement_pose(board_pose: BoardPose, rotation: float = 0):
    return PlacementPose(
        reference="FID1",
        local_position=Vec2(62.5, 5.0),
        local_rotation=Angle(degrees=rotation),
        board_pose=board_pose,
    )


def create_board_and_placement_pose(
    *, board_rotation: float = 0, placement_rotation: float = 0
) -> tuple[BoardPose, PlacementPose]:
    board_pose = create_board_pose(rotation=board_rotation)
    placement_pose = create_placement_pose(board_pose=board_pose, rotation=placement_rotation)
    return board_pose, placement_pose


def test_with_board_pose():
    pp0 = PlacementPose(reference="FID1", local_position=Vec2(62.5, 5.0), local_rotation=Angle(degrees=0))

    assert pp0.board.forward.is_identity(), "should be identity transform if no board pose is set"
    assert pp0.world_position == Vec2(62.5, 5.0), "should be at local position if no board pose is set"
    assert pp0.world_rotation.degrees == 0, "should be at local rotation if no board pose is set"

    bp1 = BoardPose.create_from_position_and_rotation(position=Vec2(50, 100), rotation=90)
    pp1 = pp0.with_board_pose(bp1)

    assert pp1.reference == pp0.reference, "reference should remain the same"
    assert pp1.local_position == pp0.local_position, "local position should remain the same"
    assert pp1.local_rotation == pp0.local_rotation, "local rotation should remain the same"

    assert pp1.board.forward != pp0.board.forward, "board transform should have changed"
    assert pp1.world_position == (45, 162.5), "world position should have changed"
    assert pp1.world_rotation.degrees == 90, "world rotation should have changed"


def test_placement_transforms():
    board_pose, placement_pose = create_board_and_placement_pose()

    placement_board_position = placement_pose.local_position
    expected_world_position = board_pose.world_position + placement_board_position
    expected_world_rotation = board_pose.world_rotation + Angle(degrees=placement_pose.local_rotation)

    # Check the basics: does the basic, non-computed pose properties match up with our known values?
    assert placement_pose.board.forward.map_point(board_pose.world_position) == (0, 0), (
        "the world -> board transform should translate by the known board position"
    )

    # Now check some of the computed properties against our expected values
    assert placement_pose.world_position == expected_world_position, (
        "calculated world position should match expected position"
    )
    assert placement_pose.board_to_local(placement_board_position) == (0, 0), (
        "should translate by the known placement board position"
    )
    assert placement_pose.world_to_local(expected_world_position) == (0, 0), (
        "world position should transform to local origin"
    )
    assert placement_pose.world_rotation == expected_world_rotation, (
        "calculated world rotation should match expected rotation"
    )


def test_placement_transforms_with_local_rotation():
    # Test transforms with the placement rotated. Placement rotations shouldn't effect the *position* of the placement,
    # but should appear within the local spatial transform. This is needed to match footprints and draw orientation
    # markers correctly.
    board_pose, placement_pose = create_board_and_placement_pose(placement_rotation=90)

    placement_board_position = placement_pose.local_position
    placement_board_rotation = placement_pose.local_rotation.degrees
    expected_world_position = board_pose.world_position + placement_board_position

    assert placement_pose.world_position.is_close(expected_world_position), (
        "world position should match expected position regardless of rotation"
    )
    assert placement_pose.local_to_world((0, 0)).is_close(board_pose.world_position + placement_board_position), (
        "local origin should map to expected world position regardless of rotation"
    )
    assert placement_pose.local_to_world((1, 0)).is_close(
        board_pose.world_position + placement_board_position + Vec2(0, 1)
    ), "local directional vector should rotate counterclockwise when transformed to world space"
    assert placement_pose.world_rotation.degrees == placement_board_rotation, (
        "world rotation should be the same as local rotation since the board has 0 rotation"
    )


def test_placement_transforms_with_board_rotation():
    # Test transforms with the board rotated, which should affect the world position of all placements.
    board_pose, placement_pose = create_board_and_placement_pose(board_rotation=90)

    placement_board_position = placement_pose.local_position
    expected_world_position = board_pose.world_position + Vec2(-placement_board_position.y, placement_board_position.x)

    # Check basics
    assert placement_pose.board.forward.map_point(board_pose.world_position) == (0, 0), (
        "world -> board should produce the same origin regardless of rotation"
    )
    assert placement_pose.board_to_local(placement_board_position) == (0, 0), (
        "board -> local should translate by the known placement board position and be unaffected by board rotation"
    )

    # This is where board rotation comes into play. Note that board rotation is counterclockwise and y points down.
    assert placement_pose.board.forward.map_point(board_pose.world_position + Vec2(1, 1)) == (1, -1), (
        "world -> board should rotate points counterclockwise"
    )
    assert placement_pose.world_position.is_close(expected_world_position), (
        "placement world position should match expected world position"
    )

    # Placement rotation should also apply. In this case, FID1's rotation is 0, so the direction vector should be
    # rotated with just the board's rotation.

    assert placement_pose.local_to_world((0, 0)).is_close(expected_world_position), (
        "local origin should map to expected world position regardless of placement rotation"
    )
    assert placement_pose.local_to_world((1, 0)).is_close(expected_world_position + Vec2(0, 1)), (
        "local directional vector should rotate counterclockwise when transformed to world space"
    )


def test_placement_transforms_with_combined_rotation():
    # Test transforms with the placement and board rotated.
    board_pose, placement_pose = create_board_and_placement_pose(board_rotation=90, placement_rotation=45)

    placement_board_position = placement_pose.local_position
    placement_board_rotation = placement_pose.local_rotation.degrees

    # Check basics
    assert placement_pose.board.forward.map_point(board_pose.world_position) == (0, 0), (
        "world -> board should produce the same origin regardless of combined rotation"
    )
    assert placement_pose.board_to_local(placement_board_position) == (0, 0), (
        "board -> local should translate by the known placement board position and be unaffected by combined rotation"
    )

    # Check combined world space rotation for the part
    assert (
        placement_pose.world_rotation.degrees
        == (90 + 45)
        == board_pose.world_rotation.degrees + placement_board_rotation
    ), "combined rotation should be the sum of the placement rotation and board rotation"


def test_placement_to_image_transform():
    _, placement_pose = create_board_and_placement_pose()

    # Create a camera pose centered on the placement
    camera_pose = CameraPose.create_from_known_properties(
        position=placement_pose.world_position,
        pixels_per_mm=10,
        image_size=(1280, 720),
    )

    p2i = placement_pose.placement_to_image_transform(camera_pose)

    # Check basics - the camera should be centered over the placement.
    assert p2i.forward.map_point(0, 0) == camera_pose.image_center, "origin should map to image center"
    assert p2i.reverse.map_point(camera_pose.image_center) == (0, 0), "image center should map to origin"

    # Check that placement rotation works as expected. Origin should be the same, but anything offset should be
    # rotated counterclockwise according to the placement orientation.
    _, placement_pose = create_board_and_placement_pose(placement_rotation=90)

    p2i = placement_pose.placement_to_image_transform(camera_pose)

    assert p2i.forward.map_point(0, 0).is_close(camera_pose.image_center), (
        "origin should map to image center regardless of rotation"
    )
    assert p2i.forward.map_point(1, 0).is_close(camera_pose.image_center + Vec2(0, -10)), (
        "directional vector should be rotated counterclockwise in image space"
    )


def test_draw_placement():
    board_pose = reference_data.create_board_pose()
    placements = reference_data.create_position_file_items()
    placement_info = placements["FID1"]

    img = reference_data.create_fiducial_image()
    ann = Annotator(img)

    placement_pose = PlacementPose(
        reference=placement_info.reference,
        local_position=placement_info.position,
        local_rotation=Angle(degrees=placement_info.rotation),
        board_pose=board_pose,
    )
    placement_pose.draw(
        annotator=ann,
        color="#0fc",
    )

    assert_images("auto", ann)


def test_draw_placement_rotated():
    board_pose = reference_data.create_board_pose()
    placements = reference_data.create_position_file_items()
    placement_info = placements["FID1"]
    placement_info.rotation = 90

    img = reference_data.create_fiducial_image()
    ann = Annotator(img)

    placement_pose = PlacementPose(
        reference=placement_info.reference,
        local_position=placement_info.position,
        local_rotation=Angle(degrees=placement_info.rotation),
        board_pose=board_pose,
    )
    placement_pose.draw(
        annotator=ann,
        color="#0fc",
    )

    assert_images("auto", ann)
