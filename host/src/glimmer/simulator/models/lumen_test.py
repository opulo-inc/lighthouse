# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pytest

from glimmer.common.geometry import Vec2, Vec3

from .lumen import LumenModel
from .part import PartModel


def test_move_limits():
    l = LumenModel()

    l.move_xyz((-10, -10, -10))
    assert l.xyz() == (0, 0, 0)
    l.move_xyz((1000, 1000, 1000))
    assert l.xyz() == (433, 487, 63)

    l.axis_limits_enabled = False

    l.move_xyz((-10, -10, -10))
    assert l.xyz() == (-10, -10, -10)
    l.move_xyz((1000, 1000, 1000))
    assert l.xyz() == (1000, 1000, 1000)


def test_add_part():
    l = LumenModel()
    part = l.add_part("LQFP-32_5x5mm_P0.5mm", position=(100, 100), rotation=45)

    assert part.xy() == (100, 100)
    assert part.r().degrees == pytest.approx(45)
    assert part.bottom_z() == l.workplane_z
    assert part.top_z() == part.z() == l.workplane_z + part.thickness()
    assert part.pose().map_origin() == (100, 100)


def test_grab_part():
    l = LumenModel()
    part = l.add_part("LQFP-32_5x5mm_P0.5mm", position=(100, 100), rotation=45)

    l.move_left_xyz(part.xyz())
    l.enable_left_vacuum()

    grabbed_part = l.left_nozzle.part()
    assert grabbed_part is not None, "nozzle should have a part"
    assert grabbed_part is part, "grabbed part should be the same instance"
    assert len(l.parts) == 0, "part should have been removed from the workspace"


def test_grab_part_miss():
    l = LumenModel()
    # Disable automatically grabbing for these tests.
    l.vacuum_drop_enabled = False

    part = l.add_part("LQFP-32_5x5mm_P0.5mm", position=(100, 100), rotation=45)

    l.move_left_xyz(part.xyz() + Vec3(0, 0, 0))
    assert l.left_nozzle.grab_part() == "vacuum_is_off", "should have missed the part (no vacuum)"

    l.move_left_xyz(part.xyz() + Vec3(0, 0, 10))
    l.enable_left_vacuum()
    assert l.left_nozzle.grab_part() == "no_part_found", "should have missed the part (z too high)"

    l.move_left_xyz(part.xyz() + Vec3(20, 20, 0))
    l.enable_left_vacuum()
    assert l.left_nozzle.grab_part() == "no_part_found", "should have missed the part (x/y too far)"

    l.left_nozzle.attach_part("LQFP-32_5x5mm_P0.5mm")
    l.move_left_xyz(part.xyz())
    assert l.left_nozzle.grab_part() == "already_has_part", "should not grab the part, the nozzle already has one"


@pytest.mark.parametrize(
    ("dx", "dy", "dr"),
    [
        # Dead center pickup with no rotation
        (0, 0, 0),
        # Off center pickups with no rotation
        (-1, -1, 0),
        (3, 2, 0),
        (-3, 1, 0),
        (2, -1, 0),
        # Center pickup with rotations
        (0, 0, 45),
        (0, 0, -45),
        (0, 0, 90),
        (0, 0, -90),
        (0, 0, 180),
        (0, 0, -180),
        # Off center pickups with rotation
        (-1, -1, -90),
        (3, 2, 45),
        (-3, 1, 60),
        (2, -1, -75),
    ],
)
def test_grabbed_part_transformation(dx: float, dy: float, dr: float):
    l = LumenModel()
    start_xy = Vec2(100, 100)
    start_r = 45
    part = l.add_part("LQFP-32_5x5mm_P0.5mm", position=start_xy, rotation=start_r)

    l.move_left_xyzr(part.xyz() + Vec2(dx, dy), dr)
    l.enable_left_vacuum()

    grabbed_part = l.left_nozzle.part()
    assert grabbed_part is not None, "nozzle should have a part"

    assert grabbed_part.xy() == pytest.approx(start_xy), "should retain world-space coordinates"
    assert grabbed_part.r().degrees == pytest.approx(45), "should retain world-space rotation"

    # Check pose after moving the nozzle
    xy_offset = Vec2(10, 10)
    l.move_left_xy(l.left_xy() + xy_offset)
    grabbed_part = l.left_nozzle.part()
    assert grabbed_part is not None, "nozzle should still have a part"
    assert grabbed_part.xy() == pytest.approx(start_xy + xy_offset), "should move in world space with the nozzle"

    # Check pose after rotating the nozzle
    r_offset = 45
    l.move_left_r(l.left_r().degrees + r_offset)
    grabbed_part = l.left_nozzle.part()
    assert grabbed_part is not None, "nozzle should still have a part"
    assert grabbed_part.r().degrees == pytest.approx(start_r + r_offset), "should rotate in world space with the nozzle"


def test_drop_part():
    l = LumenModel()
    n = l.left_nozzle
    n.attach_part("LQFP-32_5x5mm_P0.5mm", rotation=45)

    n.move_to_datum()
    n.disable_vacuum()

    assert len(l.parts) == 1, "should add the dropped part to the workspace"
    assert n.part() is None, "should remove the part from the nozzle"

    dropped_part = l.parts[0]

    assert dropped_part.xy() == l.datum_xy(), "should be positioned on the datum board"
    assert dropped_part.r().degrees == pytest.approx(45), "should retain rotation"

    n.move_xyzr((0, 0, 0), 4)

    assert dropped_part.xy() == l.datum_xy(), "part should not be affected by nozzle movement anymore"
    assert dropped_part.r().degrees == pytest.approx(45), "part should not be affected by nozzle rotation anymore"

    assert l.drop_part(n) == "no_part", "shouldn't drop a part if none is attached"


def test_drop_part_with_offset():
    l = LumenModel()
    n = l.left_nozzle
    n.attach_part("LQFP-32_5x5mm_P0.5mm", rotation=45, offset=(1, 1))

    n.move_to_datum()
    n.disable_vacuum()

    assert len(l.parts) == 1, "should add the dropped part to the workspace"
    assert n.part() is None, "should remove the part from the nozzle"

    dropped_part = l.parts[0]

    assert isinstance(dropped_part, PartModel), "should return the dropped part"
    assert dropped_part.xy() == l.datum_xy() + Vec2(1, 1), "should be positioned on the datum board with offset"
    assert dropped_part.r().degrees == pytest.approx(45), "should retain rotation"


@pytest.mark.parametrize(
    ("offset_x", "offset_y", "start_r"),
    [
        # Simplest case - no offset, no rotation
        (0, 0, 0),
        # Off center grab, no initial rotation
        (-1, -1, 0),
        (3, 2, 0),
        (-3, 1, 0),
        (2, -1, 0),
        # Centered grab with initial rotation
        (0, 0, 45),
        (0, 0, -45),
        (0, 0, 90),
        (0, 0, -90),
        (0, 0, 179),
        (0, 0, -179),
        # Off center grab with initial rotation
        (-1, -1, -90),
        (3, 2, 45),
        (-3, 1, 60),
        (2, -1, -75),
    ],
)
def test_grab_and_drop_no_change(offset_x: float, offset_y: float, start_r: float):
    l = LumenModel()
    n = l.left_nozzle
    start_xy = l.datum_xy() + Vec2(offset_x, offset_y)
    part = l.add_part("LQFP-32_5x5mm_P0.5mm", position=start_xy, rotation=start_r)

    n.move_xyzr(Vec3(l.datum_xy(), part.z()), 45)  # rotation here should not affect the results.
    n.enable_vacuum()
    assert n.part() is not None, "should successfully grab the part"

    n.disable_vacuum()
    assert len(l.parts) == 1, "should drop the part onto the workspace"
    assert n.part() is None, "should remove the part from the nozzle"

    dropped_part = l.parts[0]
    assert dropped_part.xy() == pytest.approx(start_xy), "should be positioned where it started"
    assert dropped_part.r().degrees == pytest.approx(start_r), "should be rotated as it started"


@pytest.mark.parametrize(
    ("offset_x", "offset_y", "start_r"),
    [
        # Simplest case - no offset, no rotation
        (0, 0, 0),
        # Off center grab, no initial rotation
        (-1, -1, 0),
        (3, 2, 0),
        (-3, 1, 0),
        (2, -1, 0),
        # Centered grab with initial rotation
        (0, 0, 45),
        (0, 0, -45),
        (0, 0, 90),
        (0, 0, -90),
        (0, 0, 180),
        (0, 0, -179),
        # Off center grab with initial rotation
        (-1, -1, -90),
        (3, 2, 45),
        (-3, 1, 60),
        (2, -1, -75),
    ],
)
def test_grab_and_drop_rotate_to_zero(offset_x: float, offset_y: float, start_r: float):
    l = LumenModel()
    n = l.left_nozzle
    offset_xy = Vec2(offset_x, offset_y)
    start_xy = l.datum_xy() + offset_xy
    part = l.add_part("LQFP-32_5x5mm_P0.5mm", position=start_xy, rotation=start_r)

    n.move_xyzr(Vec3(l.datum_xy(), part.z()), 0)
    n.enable_vacuum()
    assert n.part() is not None, "should successfully grab the part"

    # Move to undo the initial rotation
    n.move_r(-start_r)

    n.disable_vacuum()
    assert len(l.parts) == 1, "should drop the part onto the workspace"
    assert n.part() is None, "should remove the part from the nozzle"

    dropped_part = l.parts[0]
    assert dropped_part.r().degrees == pytest.approx(0), "should be rotated to 0 degrees"
    # The position can change due to rotating around the pick offset. A cheeky way to check this is to compare the
    # magnitude.
    delta_p = (start_xy - offset_xy - dropped_part.xy()).magnitude()
    offset_ = offset_xy.magnitude()
    assert delta_p <= offset_ * 1.01, "should not move further than the pick offset from the starting point"
