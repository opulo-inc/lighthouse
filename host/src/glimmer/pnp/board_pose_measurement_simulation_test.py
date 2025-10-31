# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import numpy as np
import pytest

from glimmer.common.geometry import Angle, Vec2

from . import reference_data
from .board_pose_measurement_simulation import simulate_once

POSITIONAL_TOLERANCE = (0.009, 0.009)  # mm
ROTATIONAL_TOLERANCE = (0.001, 0.001)  # degrees


@pytest.mark.slow
def test_no_op(save_debug_image_name):
    # Tests the case where the board is placed at the world origin, so board-space and world-space should be identical,
    # and the pose should show no translation or rotation.
    placement_poses = reference_data.create_placement_poses()

    posed = simulate_once(
        board="ftp",
        board_position=(0, 0),
        board_rotation=0,
        placement_poses=placement_poses,
        fiducial_world_positions={
            "FID1": placement_poses["FID1"].world_position,
            "FID2": placement_poses["FID2"].world_position,
            "FID3": placement_poses["FID3"].world_position,
        },
        save_as=save_debug_image_name,
    )

    assert posed.board_pose.world_position.is_close((0, 0), *POSITIONAL_TOLERANCE)
    assert posed.board_pose.world_rotation.degrees == pytest.approx(0, *ROTATIONAL_TOLERANCE)

    for placement in posed:
        ref = placement_poses[placement.name]
        assert placement.world_position.is_close(ref.world_position, *POSITIONAL_TOLERANCE)
        assert placement.world_rotation.degrees == pytest.approx(ref.world_rotation.degrees, *ROTATIONAL_TOLERANCE)


@pytest.mark.slow
def test_slight_rotation(save_debug_image_name):
    # Tests the case where the board is at the world origin but slightly rotated. Note that since the FTP's origin is
    # at the bottom left, rotation will cause the placements further away to be displaced far more than those closer.

    placement_poses = reference_data.create_placement_poses()

    posed = simulate_once(
        board="ftp",
        board_position=(0, 0),
        board_rotation=3,
        placement_poses=placement_poses,
        fiducial_world_positions={
            "FID1": placement_poses["FID1"].world_position,
            "FID2": placement_poses["FID2"].world_position,
            "FID3": placement_poses["FID3"].world_position,
        },
        save_as=save_debug_image_name,
    )

    assert posed.board_pose.world_position.is_close((0, 0), *POSITIONAL_TOLERANCE)
    assert posed.board_pose.world_rotation.degrees == pytest.approx(3, *ROTATIONAL_TOLERANCE)

    # NOTE: Not checking individual fiducial poses since it'll involve unnecessary trig. test_90_deg_rotation() does
    # a better job anyway.


@pytest.mark.slow
def test_slight_translation(save_debug_image_name):
    # Tests the case where the board is at the world origin but slightly translated.

    offset = Vec2(1, 1.5)

    placement_poses = reference_data.create_placement_poses()

    posed = simulate_once(
        board="ftp",
        board_position=offset,
        board_rotation=0,
        placement_poses=placement_poses,
        fiducial_world_positions={
            "FID1": placement_poses["FID1"].world_position,
            "FID2": placement_poses["FID2"].world_position,
            "FID3": placement_poses["FID3"].world_position,
        },
        save_as=save_debug_image_name,
    )

    assert posed.board_pose.world_position.is_close(offset, *POSITIONAL_TOLERANCE)
    assert posed.board_pose.world_rotation.degrees == pytest.approx(0, *ROTATIONAL_TOLERANCE)

    for placement in posed:
        ref = placement_poses[placement.name]
        offset_position = ref.world_position + offset
        assert placement.world_position.is_close(offset_position, *POSITIONAL_TOLERANCE)
        # Rotation should be the same.
        assert placement.world_rotation.degrees == pytest.approx(ref.world_rotation.degrees, *ROTATIONAL_TOLERANCE)


@pytest.mark.slow
def test_90_deg_rotation(save_debug_image_name):
    # Like test_slight_rotation, but tests a 90° rotation! See also test_create_from_corresponding_points_rotated

    placement_poses = reference_data.create_placement_poses()

    # NOTE: The simulator doesn't let us move outside of the workspace, so we offset everything here by x=100
    offset = Vec2(100, 0)

    fid1_pos = placement_poses["FID1"].local_position.rotate(90) + offset
    fid2_pos = placement_poses["FID2"].local_position.rotate(90) + offset
    fid3_pos = placement_poses["FID3"].local_position.rotate(90) + offset

    posed = simulate_once(
        board="ftp",
        board_position=offset,
        board_rotation=90,
        placement_poses=placement_poses,
        fiducial_world_positions={
            "FID1": fid1_pos,
            "FID2": fid2_pos,
            "FID3": fid3_pos,
        },
        save_as=save_debug_image_name,
    )

    assert posed.board_pose.world_position.is_close(offset, *POSITIONAL_TOLERANCE)
    assert posed.board_pose.world_rotation.degrees == pytest.approx(90, *ROTATIONAL_TOLERANCE)

    for placement in posed:
        ref = placement_poses[placement.name]
        offset_position = ref.world_position.rotate(90) + offset
        assert placement.world_position.is_close(offset_position, *POSITIONAL_TOLERANCE)

        offset_rotation = (ref.world_rotation + Angle(degrees=90)).normalize_180().degrees
        assert placement.world_rotation.degrees == pytest.approx(offset_rotation, *ROTATIONAL_TOLERANCE)


@pytest.mark.slow
def test_90_plus_deg_rotation(save_debug_image_name):
    # Like test_90_deg_rotation, but tests with it just over 90° while still using the same rough fiducial positions
    # as 90° degrees.

    placement_poses = reference_data.create_placement_poses()

    # NOTE: The simulator doesn't let us move outside of the workspace, so we offset everything here by x=100
    offset = Vec2(100, 0)

    fid1_pos = placement_poses["FID1"].local_position.rotate(90) + offset
    fid2_pos = placement_poses["FID2"].local_position.rotate(90) + offset
    fid3_pos = placement_poses["FID3"].local_position.rotate(90) + offset

    posed = simulate_once(
        board="ftp",
        board_position=offset,
        board_rotation=93,
        placement_poses=placement_poses,
        fiducial_world_positions={
            "FID1": fid1_pos,
            "FID2": fid2_pos,
            "FID3": fid3_pos,
        },
        save_as=save_debug_image_name,
    )

    assert posed.board_pose.world_position.is_close(offset, *POSITIONAL_TOLERANCE)
    assert posed.board_pose.world_rotation.degrees == pytest.approx(93, *ROTATIONAL_TOLERANCE)


@pytest.mark.slow
@pytest.mark.parametrize(
    "degrees",
    np.linspace(-180, 180, num=20, dtype=int),
)
def test_arbitrary_rotation(degrees: float, save_debug_image_name):
    # Similar to the other rotation tests but this tests against a range of board rotations. In each case, we have
    # "perfect" world space coordinates for the fiducials.

    placement_poses = reference_data.create_placement_poses()

    # NOTE: The simulator doesn't let us move outside of the workspace, so we offset everything here to give it some
    # space
    offset = Vec2(100, 300)

    fid1_pos = placement_poses["FID1"].local_position.rotate(degrees) + offset
    fid2_pos = placement_poses["FID2"].local_position.rotate(degrees) + offset
    fid3_pos = placement_poses["FID3"].local_position.rotate(degrees) + offset

    posed = simulate_once(
        board="ftp",
        board_position=offset,
        board_rotation=degrees,
        placement_poses=placement_poses,
        fiducial_world_positions={
            "FID1": fid1_pos,
            "FID2": fid2_pos,
            "FID3": fid3_pos,
        },
        save_as=save_debug_image_name,
    )

    position = posed.board_pose.world_position
    rotation = posed.board_pose.world_rotation

    assert position.is_close(offset, *POSITIONAL_TOLERANCE)

    # -180° is a special case, since it's equivalent to 180°.
    if degrees == -180 and rotation.degrees > 0:
        degrees = 180

    assert posed.board_pose.world_rotation.degrees == pytest.approx(degrees, *ROTATIONAL_TOLERANCE)

    for placement in posed:
        ref = placement_poses[placement.name]
        offset_position = ref.world_position.rotate(degrees) + offset
        assert placement.world_position.is_close(offset_position, *POSITIONAL_TOLERANCE)

        offset_rotation = (ref.world_rotation + Angle(degrees=degrees)).normalize_180().degrees
        assert placement.world_rotation.degrees == pytest.approx(offset_rotation, *ROTATIONAL_TOLERANCE)
