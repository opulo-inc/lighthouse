# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import numpy as np
import pytest

from glimmer.common.geometry.vec2 import Vec2

from ._test_helpers import load_reference_placements
from .board_pose_measurement_simulation import simulate_once

SAVE_IMAGES = False


@pytest.mark.slow
def test_no_op():
    # Tests the case where the board is placed at the world origin, so board-space and world-space should be identical,
    # and the pose should show no translation or rotation.
    placements = load_reference_placements()

    posed = simulate_once(
        board="ftp",
        board_position=(0, 0),
        board_rotation=0,
        placements=placements,
        fiducial_world_positions={
            "FID1": placements["FID1"].position,
            "FID2": placements["FID2"].position,
            "FID3": placements["FID3"].position,
        },
        save_as="board-pose-no-op.png" if SAVE_IMAGES else None,
    )

    assert posed.board_pose.position.is_close((0, 0), rel=1e-2, abs=1e-2)
    assert posed.board_pose.rotation.degrees == pytest.approx(0)

    for ref in ("FID1", "FID2", "FID3"):
        assert posed[ref].world_position().is_close(placements[ref].position, rel=1e-2)


@pytest.mark.slow
def test_slight_rotation():
    # Tests the case where the board is at the world origin but slightly rotated. Note that since the FTP's origin is
    # at the bottom left, rotation will cause the placements further away to be displaced far more than those closer.

    placements = load_reference_placements()

    posed = simulate_once(
        board="ftp",
        board_position=(0, 0),
        board_rotation=3,
        placements=placements,
        fiducial_world_positions={
            "FID1": placements["FID1"].position,
            "FID2": placements["FID2"].position,
            "FID3": placements["FID3"].position,
        },
        save_as="board-pose-slight-rotation.png" if SAVE_IMAGES else None,
    )

    assert posed.board_pose.position.is_close((0, 0), rel=1e-2, abs=1e-2)
    assert posed.board_pose.rotation.degrees == pytest.approx(3, rel=1e-1)

    # NOTE: Not checking individual fiducial poses since it'll involve unnecessary trig. test_90_deg_rotation() does
    # a better job anyway.


@pytest.mark.slow
def test_slight_translation():
    # Tests the case where the board is at the world origin but slightly translated.
    placements = load_reference_placements()

    posed = simulate_once(
        board="ftp",
        board_position=(1, 1),
        board_rotation=0,
        placements=placements,
        fiducial_world_positions={
            "FID1": placements["FID1"].position,
            "FID2": placements["FID2"].position,
            "FID3": placements["FID3"].position,
        },
        save_as="board-pose-slight-translation.png" if SAVE_IMAGES else None,
    )

    assert posed.board_pose.position.is_close((1, 1), rel=1e-2, abs=1e-2)
    assert posed.board_pose.rotation.degrees == pytest.approx(0, rel=1e-1, abs=1e-1)

    for ref in ("FID1", "FID2", "FID3"):
        offset_position = placements[ref].position + Vec2(1, 1)
        assert posed[ref].world_position().is_close(offset_position, rel=1e-2)


@pytest.mark.slow
def test_90_deg_rotation():
    # Like test_slight_rotation, but tests a 90° rotation! See also test_create_from_corresponding_points_rotated

    placements = load_reference_placements()

    # NOTE: The simulator doesn't let us move outside of the workspace, so we offset everything here by x=100
    offset = Vec2(100, 0)

    fid1_pos = placements["FID1"].position.rotate(90) + offset
    fid2_pos = placements["FID2"].position.rotate(90) + offset
    fid3_pos = placements["FID3"].position.rotate(90) + offset

    posed = simulate_once(
        board="ftp",
        board_position=offset,
        board_rotation=90,
        placements=placements,
        fiducial_world_positions={
            "FID1": fid1_pos,
            "FID2": fid2_pos,
            "FID3": fid3_pos,
        },
        save_as="board-pose-90-deg-rotation.png" if SAVE_IMAGES else None,
    )

    assert posed.board_pose.position.is_close(offset, rel=1e-2, abs=1e-2)
    assert posed.board_pose.rotation.degrees == pytest.approx(90, rel=1e-1, abs=1e-1)

    assert posed["FID1"].world_position().is_close(fid1_pos, rel=1e-2)
    assert posed["FID2"].world_position().is_close(fid2_pos, rel=1e-2)
    assert posed["FID3"].world_position().is_close(fid3_pos, rel=1e-2)


@pytest.mark.slow
def test_90_plus_deg_rotation():
    # Like test_90_deg_rotation, but tests with it just over 90° while still using the same rough fiducial positions
    # as 90° degrees.

    placements = load_reference_placements()

    # NOTE: The simulator doesn't let us move outside of the workspace, so we offset everything here by x=100
    offset = Vec2(100, 0)

    fid1_pos = placements["FID1"].position.rotate(90) + offset
    fid2_pos = placements["FID2"].position.rotate(90) + offset
    fid3_pos = placements["FID3"].position.rotate(90) + offset

    posed = simulate_once(
        board="ftp",
        board_position=offset,
        board_rotation=93,
        placements=placements,
        fiducial_world_positions={
            "FID1": fid1_pos,
            "FID2": fid2_pos,
            "FID3": fid3_pos,
        },
        save_as="board-pose-90-plus-deg-rotation.png" if SAVE_IMAGES else None,
    )

    assert posed.board_pose.position.is_close(offset, rel=1e-2, abs=1e-2)
    assert posed.board_pose.rotation.degrees == pytest.approx(93, rel=1e-1, abs=1e-1)


@pytest.mark.slow
def test_arbitrary_rotation():
    # Similar to the other rotation tests but this tests against a range of board rotations. In each case, we have
    # "perfect" world space coordinates for the fiducials.

    placements = load_reference_placements()

    # NOTE: The simulator doesn't let us move outside of the workspace, so we offset everything here to give it some
    # space
    offset = Vec2(100, 300)

    for n, deg in enumerate(np.linspace(-180, 180, num=20)):
        fid1_pos = placements["FID1"].position.rotate(deg) + offset
        fid2_pos = placements["FID2"].position.rotate(deg) + offset
        fid3_pos = placements["FID3"].position.rotate(deg) + offset

        posed = simulate_once(
            board="ftp",
            board_position=offset,
            board_rotation=deg,
            placements=placements,
            fiducial_world_positions={
                "FID1": fid1_pos,
                "FID2": fid2_pos,
                "FID3": fid3_pos,
            },
            save_as=f"board-pose-arbitrary-rotation-{n:03d}.png" if SAVE_IMAGES else None,
        )

        position = posed.board_pose.position
        rotation = posed.board_pose.rotation

        assert position.is_close(offset, rel=1e1, abs=1e1)

        # -180° is a special case, since it's equivalent to 180°.
        if deg == -180 and rotation.degrees > 0:
            deg = 180  # noqa: PLW2901

        assert posed.board_pose.rotation.degrees == pytest.approx(deg, rel=1e-1, abs=1e-1)
