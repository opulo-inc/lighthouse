# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import numpy as np
import rich.pretty
from pydantic import TypeAdapter

from .angle import Angle
from .bbox2 import BBox2
from .matrix3 import Matrix3
from .vec2 import Vec2


def test_construct():
    # With six-element tuple
    m6 = Matrix3((0, 1, 2, 3, 4, 5))
    assert list(m6) == [0, 1, 2, 3, 4, 5, 0, 0, 1]

    # With nin-element tuple
    m9 = Matrix3((0, 1, 2, 3, 4, 5, 6, 7, 8))
    assert list(m9) == [0, 1, 2, 3, 4, 5, 6, 7, 8]

    # With flat ndarray
    nd = np.array((0, 1, 2, 3, 4, 5, 6, 7, 8))
    mnd = Matrix3(nd)
    assert list(mnd) == [0, 1, 2, 3, 4, 5, 6, 7, 8]

    # With structured ndarray
    nd3 = np.array(((0, 1, 2), (3, 4, 5), (6, 7, 8)))
    mnd3 = Matrix3(nd3)
    assert list(mnd3) == [0, 1, 2, 3, 4, 5, 6, 7, 8]


def test_create_identity():
    m = Matrix3.create_identity()
    assert list(m) == [1, 0, 0, 0, 1, 0, 0, 0, 1]
    assert m.is_identity()

    assert m @ m == m
    assert (m @ Vec2(100, -100)) == Vec2(100, -100)


def test_create_translation():
    m = Matrix3.create_translation(100, -100)
    assert list(m) == [1, 0, 100, 0, 1, -100, 0, 0, 1]

    assert (m @ Vec2(100, -100)) == Vec2(200, -200)

    assert Matrix3.create_translation(0, 0).is_identity()


def test_create_scale():
    m = Matrix3.create_scale(2, -2)

    assert list(m) == [2, 0, 0, 0, -2, 0, 0, 0, 1]

    assert (m @ Vec2(100, -100)) == Vec2(200, 200)

    assert Matrix3.create_scale(1, 1).is_identity()


def test_create_rotation():
    # NOTE: SkMatrix (which we use as a reference) snaps right-angle transforms, but we do not. Therefore we check for
    # a nearly perfectly 90 degree rotation instead of a numerically accurate one.
    # See SkMatrix::setRotate, SkScalarSinSnapToZero, and SkScalarCosSnapToZero

    # With Angle
    m = Matrix3.create_rotation(Angle(degrees=90))
    assert (m @ Vec2(100, 0)).is_close((0, 100))

    # With radians
    m = Matrix3.create_rotation(Angle(radians=np.pi / 2))
    assert (m @ Vec2(100, 0)).is_close((0, 100))

    # With degrees
    m = Matrix3.create_rotation(90)
    assert (m @ Vec2(100, 0)).is_close((0, 100))

    # With pivot
    m = Matrix3.create_rotation(Angle(radians=np.pi / 2), pivot=(100, 100))
    tv = m @ Vec2(100, 0)
    assert tv.is_close((200, 100))
    m = Matrix3.create_rotation(-Angle(radians=np.pi / 4), pivot=(-100, -100))
    tv = m @ Vec2(100, 0)
    assert tv.is_close((112.132, -170.711), 1e-3)

    assert Matrix3.create_rotation(0).is_identity()


def test_create_rect_to_rect_empty():
    # src and dst both empty
    src = BBox2.create_empty()
    dst = BBox2.create_empty()
    assert Matrix3.create_rect_to_rect(src, dst).is_identity()

    # src empty, dst valid
    src = BBox2.create_empty()
    dst = BBox2((0, 0), (100, 100))
    assert Matrix3.create_rect_to_rect(src, dst).is_identity()

    # src valid, dst empty
    dst = BBox2((0, 0), (100, 100))
    src = BBox2.create_empty()
    assert Matrix3.create_rect_to_rect(src, dst).is_identity()


def test_create_rect_to_rect():
    # Same src and dst, should return identity matrix regardless of fill mode.
    src = BBox2((0, 0), (100, 100))
    dst = BBox2((0, 0), (100, 100))
    assert Matrix3.create_rect_to_rect(src, dst).is_identity()

    # dst is twice as large as src, but with the same origin and aspect ratio
    src = BBox2((0, 0), (100, 100))
    dst = BBox2((0, 0), (200, 200))
    m3 = Matrix3.create_rect_to_rect(src, dst)
    assert m3.get_translate() == (0, 0)
    assert m3.get_scale() == (2, 2)
    assert m3 @ src.top_left == dst.top_left
    assert m3 @ src.bottom_right == dst.bottom_right

    # src and dst are the same size, but dst is translated.
    src = BBox2((0, 0), (100, 100))
    dst = BBox2((100, 100), (200, 200))
    m3 = Matrix3.create_rect_to_rect(src, dst)
    assert m3.get_translate() == (100, 100)
    assert m3.get_scale() == (1, 1)
    assert m3 @ src.top_left == dst.top_left
    assert m3 @ src.bottom_right == dst.bottom_right

    # src has a different aspect ratio than dst. By default, this should *stretch* the transform.
    src = BBox2((0, 0), (100, 50))
    dst = BBox2((0, 0), (100, 100))
    m3 = Matrix3.create_rect_to_rect(src, dst)
    assert m3.get_scale() == (1, 2)
    assert m3 @ src.top_left == dst.top_left
    assert m3 @ src.bottom_right == dst.bottom_right

    # src has a different aspect ratio than dst but same *width*, it should now be centered vertically
    # and not modify scale at all.
    src = BBox2((0, 0), (100, 50))
    dst = BBox2((0, 0), (100, 100))
    m3 = Matrix3.create_rect_to_rect(src, dst, "center")
    assert m3.get_scale() == (1, 1)
    assert m3 @ src.top_left != dst.top_left
    assert m3 @ src.center == dst.center

    # Same src and dst, but check start and end alignment.
    m3 = Matrix3.create_rect_to_rect(src, dst, "start")
    assert m3 @ src.top_left == dst.top_left
    assert m3 @ src.center != dst.center
    m3 = Matrix3.create_rect_to_rect(src, dst, "end")
    assert m3 @ src.bottom_right == dst.bottom_right
    assert m3 @ src.center != dst.center

    # src has a different aspect ratio than dst but same *height*, it should now be centered horizontally
    # and not modify scale at all.
    src = BBox2((0, 0), (50, 100))
    dst = BBox2((0, 0), (100, 100))
    m3 = Matrix3.create_rect_to_rect(src, dst, "center")
    assert m3.get_scale() == (1, 1)
    assert m3 @ src.top_left != dst.top_left
    assert m3 @ src.center == dst.center

    # Same src and dst, but check start and end alignment.
    m3 = Matrix3.create_rect_to_rect(src, dst, "start")
    assert m3 @ src.top_left == dst.top_left
    assert m3 @ src.center != dst.center
    m3 = Matrix3.create_rect_to_rect(src, dst, "end")
    assert m3 @ src.bottom_right == dst.bottom_right
    assert m3 @ src.center != dst.center

    # More advanced test: dst is a 1:1 ratio box centered on 0,0. src is a 2:1 ratio box off in the ether.
    src = BBox2((1000, 1000), (2000, 1500))
    dst = BBox2((-100, -100), (100, 100))
    m3 = Matrix3.create_rect_to_rect(src, dst, "center")
    assert m3 @ src.center == dst.center


def test_to_and_from_column_major():
    m = Matrix3((0, 1, 2, 3, 4, 5, 6, 7, 8))

    cm = m.to_column_major()
    assert cm == (0, 3, 6, 1, 4, 7, 2, 5, 8)

    m2 = Matrix3.create_from_column_major(cm)
    assert m2 == m

    m3 = Matrix3.create_from_column_major((0, 3, 1, 4, 2, 5))
    assert list(m3) == [0, 1, 2, 3, 4, 5, 0, 0, 1]


def test_to_css():
    m = Matrix3.create_identity()
    assert m.to_css() == "matrix(1, 0, 0, 1, 0, 0)"


def test_inverses():
    m = Matrix3.create_translation(-100, 100)
    mii = m @ m.inverse()
    assert mii.is_identity()

    m = Matrix3.create_scale(2, -5)
    mii = m @ m.inverse()
    assert mii.is_identity()

    # Rotation cases need to use nearly identity due to float errors.
    m = Matrix3.create_rotation(45)
    mii = m @ m.inverse()
    assert mii.is_nearly_identity()

    m = Matrix3.create_rotation(45, (100, -100))
    mii = m @ m.inverse()
    assert mii.is_nearly_identity()

    # Combined transformations
    m = Matrix3.create_translation(-100, 100).scale(-2, 5)
    mii = m @ m.inverse()
    assert mii.is_identity()

    m = Matrix3.create_translation(-100, 100).scale(-2, 5).rotate(45)
    mii = m @ m.inverse()
    assert mii.is_nearly_identity()

    # Degenerate case of zero scale
    m = Matrix3.create_scale(0, 0)
    mii = m @ m.inverse()
    assert mii.is_zero()


def test_inverse_non_invertable():
    m = Matrix3.create_zero()
    assert m.inverse().is_zero()


def test_homography_type():
    m = Matrix3.create_identity()
    assert m.is_identity()
    assert m.is_uniform_scale_translate()
    assert m.is_scale_translate()
    assert m.is_similarity()
    assert not m.has_perspective()

    m = Matrix3.create_translation(1, 1)
    assert m.is_uniform_scale_translate()
    assert m.is_scale_translate()
    assert m.is_similarity()
    assert not m.has_perspective()

    m = Matrix3.create_scale(2, 2)
    assert m.is_uniform_scale_translate()
    assert m.is_scale_translate()
    assert m.is_similarity()
    assert not m.has_perspective()

    m = Matrix3.create_translation(1, 1).scale(2, 2)
    assert m.is_uniform_scale_translate()
    assert m.is_scale_translate()
    assert m.is_similarity()
    assert not m.has_perspective()

    m = Matrix3.create_rotation(90)
    assert not m.is_uniform_scale_translate()
    assert not m.is_scale_translate()
    assert m.is_similarity()
    assert not m.has_perspective()

    m = Matrix3.create_rotation(90, pivot=(100, -100))
    assert not m.is_uniform_scale_translate()
    assert not m.is_scale_translate()
    assert m.is_similarity()
    assert not m.has_perspective()

    # Reflection is still uniform and similar
    m = Matrix3.create_translation(1, 1).scale(2, -2)
    assert m.is_uniform_scale_translate()
    assert m.is_scale_translate()
    assert m.is_similarity()
    assert not m.has_perspective()

    # Non-uniform scale
    m = Matrix3.create_scale(2, 5)
    assert not m.is_uniform_scale_translate()
    assert m.is_scale_translate()
    assert not m.is_similarity()
    assert not m.has_perspective()

    # Perspective
    m = Matrix3((1, 0, 0, 0, 1, 0, 0.5, 0, 1))
    assert not m.is_uniform_scale_translate()
    assert not m.is_scale_translate()
    assert not m.is_similarity()
    assert m.has_perspective()


def test_eq():
    m1 = Matrix3.create_identity()
    m2 = Matrix3.create_identity()
    m3 = Matrix3.create_translation(100, 100)
    m4 = Matrix3.create_translation(100, 100)

    assert m1 == m2
    assert m2 == m1
    assert m3 == m4
    assert m4 == m3

    assert m1 != m3
    assert m4 != m1


def test_elements_and_getitem():
    m1 = Matrix3.create_identity()
    assert list(m1.elements) == list(m1) == [1, 0, 0, 0, 1, 0, 0, 0, 1]

    assert len(m1) == 9
    for n in range(len(m1)):
        assert m1[n] == m1.elements[n]


def test_concat_matmul_with_identity():
    i = Matrix3.create_identity()
    t = Matrix3.create_translation(-100, 100)
    s = Matrix3.create_scale(2, -2)
    r = Matrix3.create_rotation(90)

    assert i.concat(t) == t
    assert t.concat(i) == t
    assert i.concat(s) == s
    assert s.concat(i) == s
    assert i.concat(r) == r
    assert r.concat(i) == r

    # Same operations just with matmul
    assert i @ t == t
    assert t @ i == t
    assert i @ s == s
    assert s @ i == s
    assert i @ r == r
    assert r @ i == r


def test_concat_matmul():
    t1 = Matrix3.create_translation(100, 100)
    t2 = Matrix3.create_translation(-100, -100)
    assert t1.concat(t2) == Matrix3.create_identity()
    assert t1 @ t2 == Matrix3.create_identity()

    s1 = Matrix3.create_scale(2, 2)
    s2 = Matrix3.create_scale(0.5, 0.5)
    assert s1.concat(s2) == Matrix3.create_identity()
    assert s1 @ s2 == Matrix3.create_identity()

    r1 = Matrix3.create_rotation(180)
    r2 = Matrix3.create_rotation(-180)
    assert r1.concat(r2) == Matrix3.create_identity()
    assert r1 @ r2 == Matrix3.create_identity()

    st = s1.concat(t1)
    assert st.map_point(0, 0) == (200, 200)


def test_map_origin():
    t1 = Matrix3.create_translation(100, 100)
    assert t1.map_origin() == (100, 100)


def test_map_point():
    t1 = Matrix3.create_translation(100, 100)

    # with two arguments
    assert t1.map_point(-100, -100) == (0, 0)

    # with one tuple argument
    assert t1.map_point((-100, -100)) == (0, 0)

    # with one vector argument
    assert t1.map_point(Vec2(-100, -100)) == (0, 0)


def test_map_points():
    t1 = Matrix3.create_translation(100, 100)

    points = [Vec2(0, 0), Vec2(100, 100), Vec2(-100, -100)]
    expected = [Vec2(100, 100), Vec2(200, 200), Vec2(0, 0)]

    # with list of vectors
    assert list(t1.map_points(points)) == expected

    # with list of tuples
    point_tuples = [(p.x, p.y) for p in points]
    assert list(t1.map_points(point_tuples)) == expected


def test_map_radius():
    i1 = Matrix3.create_identity()
    s1 = Matrix3.create_scale(2, 2)
    s2 = Matrix3.create_scale(2, 4)
    t1 = Matrix3.create_translation(100, 100)
    r1 = Matrix3.create_rotation(90)

    # With identity it should return the exact same number
    assert i1.map_radius(42) == 42

    # With translation only it should return the exact same number
    assert t1.map_radius(42) == 42

    # With uniform scale of 2x, should return twice the radius
    assert s1.map_radius(42) == 84

    # With non-uniform scale of (2, 4), it should return the geometric mean of 42 * 2 and 42 * 4.
    assert round(s2.map_radius(42)) == 119

    # With rotation only, should return the exact same number
    assert r1.map_radius(42) == 42

    # With differing combinations of scale, translate, and rotation, it should consistently only account for scaling and
    # ignore rotation and translation in the calculation.
    assert (t1 @ r1 @ s1).map_radius(42) == 84
    assert (t1 @ s1 @ r1).map_radius(42) == 84
    assert (s1 @ r1 @ t1).map_radius(42) == 84


def test_map_vector():
    t1 = Matrix3.create_translation(100, 100)
    assert t1.map_vector((1, 1)) == (1, 1)
    assert t1.map_vector((-1, -1)) == (-1, -1)

    ts1 = Matrix3.create_scale(2, 0.5) @ t1
    assert ts1.map_vector((1, 1)) == (2, 0.5)
    assert ts1.map_vector((-1, -1)) == (-2, -0.5)

    tr1 = Matrix3.create_rotation(Angle(degrees=90)) @ t1
    assert tr1.map_vector((1, 1)) == (-1, 1)


def test_map_direction():
    t1 = Matrix3.create_translation(100, 100)
    assert t1.map_direction((1, 0)) == Angle(degrees=0)
    assert t1.map_direction((0, 1)) == Angle(degrees=90)

    ts1 = Matrix3.create_scale(2, -2) @ t1
    assert ts1.map_direction((1, 0)) == Angle(degrees=0)
    assert ts1.map_direction((0, 1)) == Angle(degrees=-90)


def test_map_with_perspective():
    m = Matrix3([1, 0, 0, 0, 1, 0, 0, 0, 2])

    assert m.map_point(0, 0) == (0, 0)
    assert m.map_point(1, 1) == (0.5, 0.5)
    assert m.map_vector((0, 0)) == (0, 0)
    assert m.map_vector((1, 1)) == (0.5, 0.5)
    assert m.map_radius(1) == 0.5


def test_rich_repr():
    a = Matrix3.create_identity()
    rrepr = rich.pretty.pretty_repr(a)
    assert rrepr == "Matrix3(1.0, 0.0, 0.0, 0.0, 1.0, 0.0)"


def test_repr():
    a = Matrix3.create_identity()
    repr_ = repr(a)
    assert repr_ == "Matrix3([1, 0, 0, 0, 1, 0])"

    a = Matrix3([1, 2, 3, 4, 5, 6, 7, 8, 9])
    repr_ = repr(a)
    assert repr_ == "Matrix3([1, 2, 3, 4, 5, 6, 7, 8, 9])"


def test_str_format():
    a = Matrix3.create_identity()
    assert f"{a}" == "Matrix3(1, 0, 0, 0, 1, 0)"
    assert f"{a::l}" == "Matrix3([1, 0, 0, 0, 1, 0])"
    assert f"{a::s}" == "[1, 0, 0, 0, 1, 0]"

    a = Matrix3([1, 2, 3, 4, 5, 6, 7, 8, 9])
    assert f"{a}" == "Matrix3(1, 2, 3, 4, 5, 6, 7, 8, 9)"
    assert f"{a::l}" == "Matrix3([1, 2, 3, 4, 5, 6, 7, 8, 9])"
    assert f"{a::s}" == "[1, 2, 3, 4, 5, 6, 7, 8, 9]"


def test_pydantic():
    m = Matrix3.create_identity()
    adapter = TypeAdapter(Matrix3)

    assert adapter.validate_python((1, 0, 0, 0, 1, 0)) == m
    assert adapter.validate_python((1.0, 0.0, 0.0, 0.0, 1.0, 0.0)) == m
    assert adapter.validate_python((1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0)) == m
    assert adapter.validate_python(("1", "0", "0", "0", "1", "0")) == m
    assert adapter.validate_python(("1", "0", "0", "0", "1", "0", "0", "0", "1")) == m
    assert adapter.validate_json("[1,0,0,0,1,0]") == m
    assert adapter.validate_json("[1,0,0,0,1,0,0,0,1]") == m
    assert adapter.validate_json('["1","0","0","0","1","0"]') == m
    assert adapter.validate_json('["1","0","0","0","1","0","0","0","1"]') == m

    assert adapter.dump_json(m) == b"[1.0,0.0,0.0,0.0,1.0,0.0,0.0,0.0,1.0]"
