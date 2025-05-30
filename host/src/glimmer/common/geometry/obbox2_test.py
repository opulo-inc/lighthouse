# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import numpy as np
import pytest
import rich.pretty
from pydantic import TypeAdapter

from .angle import Angle
from .matrix3 import Matrix3
from .obbox2 import OBBox2
from .vec2 import Vec2


def test_construct():
    bb = OBBox2((100, 100), (50, 100), Angle(degrees=90))

    assert bb.center == (100, 100)
    assert bb.size == (50, 100)
    assert bb.rotation.degrees == 90


def test_from_points_simple():
    bb = OBBox2.create_from_points([(0, 0), (20, 10), (20, 0), (0, 10)])
    assert bb.center == (10, 5)
    assert bb.size == (20, 10)
    assert bb.rotation.degrees in (0, 180)

    bb = OBBox2.create_from_points([(0, 0), (10, 20), (0, 20), (10, 0)])
    assert bb.center == (5, 10)
    assert bb.size == (10, 20)
    assert bb.rotation.degrees in (0, 180)

    bb = OBBox2.create_from_points([(50 + 0, 50 + 0), (50 + 20, 50 + 10), (50 + 20, 50 + 0), (50 + 0, 50 + 10)])
    assert bb.center == (50 + 10, 50 + 5)
    assert bb.size == (20, 10)
    assert bb.rotation.degrees in (0, 180)

    bb = OBBox2.create_from_points([Vec2(p) for p in [(0, 0), (20, 10), (20, 0), (0, 10)]])
    assert bb.center == (10, 5)
    assert bb.size == (20, 10)
    assert bb.rotation.degrees in (0, 180)


def test_from_points_reciprocal():
    bb0 = OBBox2((75, 100), (50, 100), Angle(degrees=90))
    bb1 = OBBox2.create_from_points(bb0.corners)
    assert bb1.is_equivalent(bb0)

    bb0 = OBBox2((75, 100), (50, 100), Angle(degrees=45))
    bb1 = OBBox2.create_from_points(bb0.corners)
    assert bb1.is_equivalent(bb0)

    bb0 = OBBox2((75, 100), (50, 100), Angle(degrees=-45))
    bb1 = OBBox2.create_from_points(bb0.corners)
    assert bb1.is_equivalent(bb0)


def test_from_points_empty():
    bb0 = OBBox2.create_from_points([])
    assert bb0.is_empty()

    bb1 = OBBox2.create_from_points([(0, 0)])
    assert bb1.is_empty()

    bb2 = OBBox2.create_from_points([(0, 0), (1, 1)])
    assert bb2.is_empty()


def test_from_points_invalid():
    bb0 = OBBox2.create_from_points([(0, 0), (0, 0), (0, 0), (0, 0)])
    assert bb0.is_empty()


def test_from_points_opencv_equivalence():
    # This test checks our use of Shapely's from_points() against opencv's minAreaRect()
    # This test geometry is a rectangle with w, h of 10, 20, a rotation of 0 degrees, and a center at (5, 10).
    points0 = np.array([[0, 0], [10, 0], [10, 20], [0, 20]])
    bb0_cv = OBBox2.create_from_points(points0, _implementation="opencv")
    bb0_shapely = OBBox2.create_from_points(points0, _implementation="shapely")
    assert not bb0_cv.is_empty()
    assert not bb0_shapely.is_empty()
    assert bb0_cv.is_equivalent(bb0_shapely)


def test_from_points_opencv_equivalence_edge_case():
    # OpenCV will end up computing this using 32-bit floats, so some looseness is needed during comparison due to
    # floating point errors. As such, is_equivalent() won't work for assertion, so we assert properties individually.
    # Additionally, OpenCV's minAreaRect() returns a different envelope here, but they *should* have roughly the same
    # area.
    points1 = np.array([[50, 100], [30, 20], [110, 40], [200, 20]])
    bb1_cv = OBBox2.create_from_points(points1, _implementation="opencv").normalize()
    bb1_shapely = OBBox2.create_from_points(points1, _implementation="shapely").normalize()

    assert not bb1_cv.is_empty()
    assert not bb1_shapely.is_empty()
    assert bb1_cv.area == pytest.approx(bb1_shapely.area, rel=1e-3)


def test_corners():
    bb = OBBox2((42, 52), (10, 20), Angle(degrees=0))

    assert bb.top_left == (42 - 5, 52 - 10)
    assert bb.top_right == (42 + 5, 52 - 10)
    assert bb.bottom_left == (42 - 5, 52 + 10)
    assert bb.bottom_right == (42 + 5, 52 + 10)

    # Rotated 90 degrees, so top left becomes top right and so on.
    bb = OBBox2((42, 52), (10, 20), Angle(degrees=90))
    assert bb.top_left == (42 + 10, 52 - 5)
    assert bb.top_right == (42 + 10, 52 + 5)
    assert bb.bottom_left == (42 - 10, 52 - 5)
    assert bb.bottom_right == (42 - 10, 52 + 5)


def test_bbox2d():
    obb = OBBox2((42, 52), (10, 20), Angle(degrees=0))
    abb = obb.bbox2
    assert abb.start == (42 - 5, 52 - 10)
    assert abb.end == (42 + 5, 52 + 10)

    obb = OBBox2((42, 52), (10, 20), Angle(degrees=90))
    abb = obb.bbox2
    assert abb.start == (42 - 10, 52 - 5)
    assert abb.end == (42 + 10, 52 + 5)


def test_swap_dimensions():
    bb0 = OBBox2((42, 52), (50, 10), Angle(degrees=0))
    bb_swap_1 = bb0.swap_dimensions()
    bb_swap_2 = bb_swap_1.swap_dimensions()
    bb_swap_3 = bb_swap_2.swap_dimensions()
    bb_swap_4 = bb_swap_3.swap_dimensions()

    assert bb_swap_1.center == (42, 52)
    assert bb_swap_1.size == (10, 50)
    assert bb_swap_1.rotation.degrees == 90
    assert bb_swap_1.is_equivalent(bb0)

    assert bb_swap_2.center == (42, 52)
    assert bb_swap_2.size == (50, 10)
    assert bb_swap_2.rotation.degrees == 0
    assert bb_swap_2.is_equivalent(bb0)

    assert bb_swap_3.center == (42, 52)
    assert bb_swap_3.size == (10, 50)
    assert bb_swap_3.rotation.degrees == 90
    assert bb_swap_3.is_equivalent(bb0)

    assert bb_swap_4.center == (42, 52)
    assert bb_swap_4.size == (50, 10)
    assert bb_swap_4.rotation.degrees == 0
    assert bb_swap_4.is_equivalent(bb0)


def test_normalized():
    bb0 = OBBox2((42, 52), (50, 10), Angle(degrees=-270))
    bb0n = bb0.normalize()

    assert bb0n.width >= bb0n.height
    assert bb0n.rotation.degrees == -90
    assert bb0n.is_equivalent(bb0)
    assert bb0n.normalize() == bb0n

    bb1 = OBBox2((42, 52), (10, 50), Angle(degrees=0))
    bb1n = bb1.normalize()

    assert bb1n.width >= bb1n.height
    assert bb1n.rotation.degrees == 90
    assert bb1n.is_equivalent(bb1)
    assert bb1n.normalize() == bb1n

    assert bb1n.is_equivalent(bb0n)


@pytest.mark.parametrize(
    ("start_angle", "expected_angle", "size_flipped"),
    [
        (0, 0, False),
        (90, 0, True),
        (-90, 0, True),
        (180, 0, False),
        (-180, 0, False),
        (45, 45, False),
        (-45, -45, False),
        (135, -45, False),
        (225, 45, False),
    ],
)
def test_normalized_45(start_angle, expected_angle, size_flipped):
    bb0 = OBBox2((0, 0), (50, 10), Angle(degrees=start_angle))
    bb0n = bb0.normalize_45()

    if size_flipped:
        assert bb0n.size == (10, 50)
    else:
        assert bb0n.size == (50, 10)

    assert bb0n.rotation.degrees == expected_angle
    assert bb0n.is_equivalent(bb0)


def test_enclosing_circle():
    bb0 = OBBox2((0, 0), (3, 4), Angle(degrees=0))
    assert bb0.enclosing_circle == (0, 0, 2.5)

    bb1 = OBBox2((10, 20), (4, 3), Angle(degrees=0))
    assert bb1.enclosing_circle == (10, 20, 2.5)

    bb2 = OBBox2((10, 20), (39, 80), Angle(degrees=0))
    assert bb2.enclosing_circle == (10, 20, 44.5)


def test_equivalence():
    # Same width height, angle is multiple of 90.
    bb0 = OBBox2((42, 52), (10, 10), Angle(degrees=0))
    bb90 = OBBox2((42, 52), (10, 10), Angle(degrees=90))
    bbn90 = OBBox2((42, 52), (10, 10), Angle(degrees=-90))
    bb180 = OBBox2((42, 52), (10, 10), Angle(degrees=180))
    bb270 = OBBox2((42, 52), (10, 10), Angle(degrees=270))
    bb360 = OBBox2((42, 52), (10, 10), Angle(degrees=360))

    assert bb0.is_equivalent(bb0)
    assert bb0.is_equivalent(bb90)
    assert bb0.is_equivalent(bbn90)
    assert bb0.is_equivalent(bb180)
    assert bb0.is_equivalent(bb270)
    assert bb0.is_equivalent(bb360)
    assert bb90.is_equivalent(bb360)

    # Translated
    bb_translated = OBBox2((11, 12), (10, 10), Angle(degrees=0))
    assert not bb0.is_equivalent(bb_translated)

    # Rotated 45 degrees
    bb45 = OBBox2((42, 52), (10, 10), Angle(degrees=45))
    assert not bb0.is_equivalent(bb45)

    # Width/height swapped and rotated 90 degrees
    bbwide0 = OBBox2((42, 52), (20, 10), Angle(degrees=0))
    bbtall90 = OBBox2((42, 52), (10, 20), Angle(degrees=90))
    bbtalln90 = OBBox2((42, 52), (10, 20), Angle(degrees=-90))

    assert bbwide0.is_equivalent(bbtall90)
    assert bbwide0.is_equivalent(bbtalln90)
    assert bbtall90.is_equivalent(bbtalln90)


def test_equality():
    a = OBBox2((42, 52), (10, 10), Angle(degrees=0))
    b = OBBox2((42, 52), (10, 10), Angle(degrees=0))
    c = OBBox2((40, 50), (10, 10), Angle(degrees=0))
    d = OBBox2((42, 52), (11, 11), Angle(degrees=0))
    e = OBBox2((42, 52), (10, 10), Angle(degrees=90))

    assert a == b
    assert a != c
    assert a != d
    assert a != e


def test_overlap_area():
    a = OBBox2((0, 0), (20, 10), Angle(degrees=0))
    b = OBBox2((0, 0), (20, 10), Angle(degrees=90))

    assert a.intersection_area(b) == 100

    c = OBBox2((100, 100), (10, 10), Angle(degrees=0))

    assert a.intersection_area(c) == 0
    assert b.intersection_area(c) == 0

    assert c.intersection_area(c) == c.area


def test_intersection_over_union():
    a = OBBox2((0, 0), (10, 10), Angle(degrees=0))
    b = OBBox2((5, 5), (10, 10), Angle(degrees=0))
    c = OBBox2((20, 20), (10, 10), Angle(degrees=0))

    assert a.intersection_over_union(a) == 1
    assert a.intersection_over_union(b) == 1 / 7
    assert b.intersection_over_union(a) == 1 / 7
    assert a.intersection_over_union(c) == 0


def test_contains_point():
    bb = OBBox2((0, 0), (10, 5), 0)
    assert bb.contains_point((0, 0))
    assert bb.contains_point((5, 2.5))
    assert bb.contains_point((-5, 2.5))
    assert bb.contains_point((5, -2.5))
    assert bb.contains_point((-5, -2.5))
    assert not bb.contains_point((5.1, 2.6))
    assert not bb.contains_point((-5.1, 2.6))
    assert not bb.contains_point((5.1, -2.6))
    assert not bb.contains_point((-5.1, -2.6))

    # Translated
    bb = OBBox2((5, 10), (10, 5), 0)
    assert bb.contains_point((5, 10))
    assert bb.contains_point((5 + 5, 10 + 2.5))
    assert bb.contains_point((5 - 5, 10 - 2.5))
    assert bb.contains_point((5 + 5, 10 - 2.5))
    assert bb.contains_point((5 - 5, 10 + 2.5))
    assert not bb.contains_point((5 + 5.1, 10 + 2.6))
    assert not bb.contains_point((5 - 5.1, 10 - 2.6))
    assert not bb.contains_point((5 + 5.1, 10 - 2.6))
    assert not bb.contains_point((5 - 5.1, 10 + 2.6))

    # Translated & rotated
    bb = OBBox2((5, 10), (10, 5), 90)
    assert bb.contains_point((5, 10))
    assert bb.contains_point((5 + 2.5, 10 + 5))
    assert bb.contains_point((5 - 2.5, 10 - 5))
    assert bb.contains_point((5 + 2.5, 10 - 5))
    assert bb.contains_point((5 - 2.5, 10 + 5))
    assert not bb.contains_point((5 + 2.6, 10 + 5.1))
    assert not bb.contains_point((5 - 2.6, 10 - 5.1))
    assert not bb.contains_point((5 + 2.6, 10 - 5.1))
    assert not bb.contains_point((5 - 2.6, 10 + 5.1))

    # Corner invariant - corners should always be inside the obb
    for deg in np.linspace(-360, 360, num=20):
        bb = OBBox2((42, 96), (20, 10), rotation=deg)
        for corner in bb.corners:
            assert bb.contains_point(corner)
            beyond_corner = bb.center + (bb.center - corner).scale(1.001)
            assert not bb.contains_point(beyond_corner)

    # Edge invariant - points on each edge should be inside the obb
    for deg in np.linspace(-360, 360, num=20):
        bb = OBBox2((42, 96), (20, 10), rotation=deg)
        right_edge = bb.center + Vec2(bb.width / 2, 0).rotate(deg)
        left_edge = bb.center + Vec2(-bb.width / 2, 0).rotate(deg)
        top_edge = bb.center + Vec2(0, bb.height / 2).rotate(deg)
        bottom_edge = bb.center + Vec2(0, -bb.height / 2).rotate(deg)

        for edge in (right_edge, left_edge, top_edge, bottom_edge):
            assert bb.contains_point(edge)
            beyond_edge = bb.center + (bb.center - edge).scale(1.001)
            assert not bb.contains_point(beyond_edge)


def test_grow():
    bb0 = OBBox2((0, 0), (10, 20), 0)
    bb1 = bb0.grow(5, 10)
    assert bb1.size == (15, 30)
    bb2 = bb0.grow(-5, -10)
    assert bb2.size == (5, 10)


def test_transform():
    matrix_tr = Matrix3.create_translation(Vec2(10, 20)) @ Matrix3.create_rotation(Angle(degrees=90))
    bb0 = OBBox2((0, 0), (10, 20), Angle(degrees=0))
    bb0 = bb0.transform(matrix_tr)

    assert bb0.center.is_close(Vec2(10, 20))
    assert bb0.size.is_close(Vec2(10, 20))
    assert bb0.rotation.degrees == pytest.approx(90)

    # Uniform scale should produce valid results
    matrix_s = Matrix3.create_scale(2, -2)
    bb0 = OBBox2((5, 10), (10, 20), Angle(degrees=45))
    bb1 = bb0.transform(matrix_s)

    assert bb1.center.is_close(Vec2(10, -20))
    assert bb1.size.is_close(Vec2(20, 40))
    assert bb1.rotation.degrees == pytest.approx(-45)

    # Non-uniform scale produces nonsensical results.
    matrix_s = Matrix3.create_scale(2, -0.5)
    bb0 = OBBox2((5, 10), (10, 20), Angle(degrees=45))
    bb1 = bb0.transform(matrix_s)

    # center should be preserved
    assert bb1.center.is_close(Vec2(10, -5))
    # but size will be wacky
    assert not bb1.size.is_close(Vec2(20, 10))
    # as will rotation
    assert bb1.rotation.degrees != pytest.approx(-45)


def test_repr():
    bb0 = OBBox2((42, 52), (10, 10), Angle(degrees=0))
    repr_ = repr(bb0)
    assert repr_ == "OBBox2(center=(42, 52), size=(10, 10), rotation=Angle(degrees=0))"


def test_rich_repr():
    bb0 = OBBox2((42, 52), (10, 10), Angle(degrees=0))
    rrepr = rich.pretty.pretty_repr(bb0)
    assert rrepr == "OBBox2(center=(42.0, 52.0), size=(10.0, 10.0), rotation=Angle(degrees=0))"


def test_str_format():
    bb0 = OBBox2((42.2, 52.5), (10.1, 10.2), Angle(degrees=90))

    assert f"{bb0}" == "OBBox2((42.2, 52.5), (10.1, 10.2), 90 deg)"
    assert f"{bb0::l}" == "OBBox2(center=(42.2, 52.5), size=(10.1, 10.2), rotation=Angle(degrees=90))"
    assert f"{bb0::s}" == "[(42.2, 52.5), 10.1 x 10.2, 90°]"


def test_pydantic():
    bb0 = OBBox2((42, 52), (10, 20), Angle(degrees=0))

    adapter = TypeAdapter(OBBox2)

    assert adapter.validate_python(bb0) == bb0

    print(adapter.dump_json(bb0))

    assert adapter.dump_json(bb0) == b'{"center":[42.0,52.0],"size":[10.0,20.0],"rotation":0.0}'

    bb1 = adapter.validate_json(adapter.dump_json(bb0))
    assert bb1 == bb0, "should be able to serialize and deserialize OBBox2"
