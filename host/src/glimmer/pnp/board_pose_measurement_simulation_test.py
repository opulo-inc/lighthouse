# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from typing import cast

import numpy as np
import pytest

from glimmer.common.geometry.vec2 import Vec2
from glimmer.common.numpy_ext import Float64Array

from . import reference_data
from .board_pose_measurement_simulation import simulate_once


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

    assert posed.board_pose.world_position.is_close((0, 0), rel=1e-2, abs=1e-2)
    assert posed.board_pose.world_rotation.degrees == pytest.approx(0)

    for ref in ("FID1", "FID2", "FID3"):
        assert posed[ref].world_position.is_close(placement_poses[ref].local_position, rel=1e-2)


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

    assert posed.board_pose.world_position.is_close((0, 0), rel=1e-2, abs=1e-2)
    assert posed.board_pose.world_rotation.degrees == pytest.approx(3, rel=1e-1)

    # NOTE: Not checking individual fiducial poses since it'll involve unnecessary trig. test_90_deg_rotation() does
    # a better job anyway.


@pytest.mark.slow
def test_slight_translation(save_debug_image_name):
    # Tests the case where the board is at the world origin but slightly translated.

    placement_poses = reference_data.create_placement_poses()

    posed = simulate_once(
        board="ftp",
        board_position=(1, 1),
        board_rotation=0,
        placement_poses=placement_poses,
        fiducial_world_positions={
            "FID1": placement_poses["FID1"].world_position,
            "FID2": placement_poses["FID2"].world_position,
            "FID3": placement_poses["FID3"].world_position,
        },
        save_as=save_debug_image_name,
    )

    assert posed.board_pose.world_position.is_close((1, 1), rel=1e-2, abs=1e-2)
    assert posed.board_pose.world_rotation.degrees == pytest.approx(0, rel=1e-1, abs=1e-1)

    for ref in ("FID1", "FID2", "FID3"):
        offset_position = placement_poses[ref].local_position + Vec2(1, 1)
        assert posed[ref].world_position.is_close(offset_position, rel=1e-2)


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

    assert posed.board_pose.world_position.is_close(offset, rel=1e-2, abs=1e-2)
    assert posed.board_pose.world_rotation.degrees == pytest.approx(90, rel=1e-1, abs=1e-1)

    assert posed["FID1"].world_position.is_close(fid1_pos, rel=1e-2)
    assert posed["FID2"].world_position.is_close(fid2_pos, rel=1e-2)
    assert posed["FID3"].world_position.is_close(fid3_pos, rel=1e-2)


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

    assert posed.board_pose.world_position.is_close(offset, rel=2e-2, abs=2e-2)
    assert posed.board_pose.world_rotation.degrees == pytest.approx(93, rel=1e-1, abs=1e-1)


@pytest.mark.slow
def test_arbitrary_rotation(save_debug_images):
    # Similar to the other rotation tests but this tests against a range of board rotations. In each case, we have
    # "perfect" world space coordinates for the fiducials.

    placement_poses = reference_data.create_placement_poses()

    # NOTE: The simulator doesn't let us move outside of the workspace, so we offset everything here to give it some
    # space
    offset = Vec2(100, 300)

    for n, deg in enumerate(cast(Float64Array, np.linspace(-180, 180, num=20))):
        fid1_pos = placement_poses["FID1"].local_position.rotate(deg) + offset
        fid2_pos = placement_poses["FID2"].local_position.rotate(deg) + offset
        fid3_pos = placement_poses["FID3"].local_position.rotate(deg) + offset

        posed = simulate_once(
            board="ftp",
            board_position=offset,
            board_rotation=deg,
            placement_poses=placement_poses,
            fiducial_world_positions={
                "FID1": fid1_pos,
                "FID2": fid2_pos,
                "FID3": fid3_pos,
            },
            save_as=f"test_arbitrary_rotation-{n:03d}.png" if save_debug_images else None,
        )

        position = posed.board_pose.world_position
        rotation = posed.board_pose.world_rotation

        assert position.is_close(offset, rel=1e1, abs=1e1)

        # -180° is a special case, since it's equivalent to 180°.
        if deg == -180 and rotation.degrees > 0:
            deg = 180  # noqa: PLW2901

        assert posed.board_pose.world_rotation.degrees == pytest.approx(deg, rel=1e-1, abs=1e-1)
