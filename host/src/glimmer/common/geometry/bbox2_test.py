# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import rich.pretty
from pydantic import TypeAdapter

from .bbox2 import BBox2
from .matrix3 import Matrix3
from .vec2 import Vec2


def test_construct():
    bb = BBox2()
    assert bb.x1 == 0
    assert bb.y1 == 0
    assert bb.x2 == 0
    assert bb.y2 == 0

    bb = BBox2(Vec2(0, 1), Vec2(2, 3))
    assert bb.x1 == bb.start.x == 0
    assert bb.y1 == bb.start.y == 1
    assert bb.x2 == bb.end.x == 2
    assert bb.y2 == bb.end.y == 3


def test_from_center_and_size():
    bb = BBox2.create_center_and_size((0, 0), (10, 20))
    assert bb.start == (-5, -10)
    assert bb.end == (5, 10)
    assert bb.size == (10, 20)

    bb = BBox2.create_center_and_size((0, 0), (-10, -20))
    assert bb.start == (-5, -10)
    assert bb.end == (5, 10)
    assert bb.size == (10, 20)

    bb = BBox2.create_center_and_size((100, 200), (10, 20))
    assert bb.start == (95, 190)
    assert bb.end == (105, 210)
    assert bb.size == (10, 20)


def test_from_points():
    bb = BBox2.create_from_points(Vec2(-1, -1), Vec2(0, 0), Vec2(1, 1), Vec2(0.5, 0.5))
    assert bb.x1 == -1
    assert bb.y1 == -1
    assert bb.x2 == 1
    assert bb.y2 == 1
    assert bb.w == 2
    assert bb.h == 2


def test_combine():
    bb_q1 = BBox2(Vec2(0, 0), Vec2(1, 1))
    bb_q2 = BBox2(Vec2(0, 0), Vec2(-1, 1))
    bb_q3 = BBox2(Vec2(0, 0), Vec2(-1, -1))
    bb_q4 = BBox2(Vec2(0, 0), Vec2(1, -1))

    assert BBox2.create_combined(bb_q1) == bb_q1
    assert BBox2.create_combined(bb_q2) == bb_q2
    assert BBox2.create_combined(bb_q3) == bb_q3
    assert BBox2.create_combined(bb_q4) == bb_q4
    assert BBox2.create_combined(bb_q1, bb_q2) == BBox2(Vec2(-1, 1), Vec2(1, 0))
    assert BBox2.create_combined(bb_q2, bb_q3) == BBox2(Vec2(-1, 1), Vec2(0, -1))
    assert BBox2.create_combined(bb_q3, bb_q4) == BBox2(Vec2(-1, -1), Vec2(1, 0))
    assert BBox2.create_combined(bb_q4, bb_q1) == BBox2(Vec2(0, 1), Vec2(1, -1))


def test_props():
    bb = BBox2(Vec2(-1, -1), Vec2(1, 1))
    assert bb.start.x == bb.x1 == -1
    assert bb.start.y == bb.y1 == -1
    assert bb.end.x == bb.x2 == 1
    assert bb.end.y == bb.y2 == 1
    assert bb.start == bb.top_left == Vec2(-1, -1)
    assert bb.end == bb.bottom_right == Vec2(1, 1)
    assert bb.top_right == Vec2(1, -1)
    assert bb.bottom_left == Vec2(-1, 1)
    assert bb.center == Vec2(0, 0)
    assert bb.size == (2, 2)
    assert not bb.is_empty()

    bb = BBox2((10, 20), (25, 45))
    assert bb.start == (10, 20)
    assert bb.end == (25, 45)
    assert bb.size == (15, 25)
    assert bb.center == (17.5, 32.5)


def test_empty():
    assert BBox2(Vec2(0, 0), Vec2(0, 0)).is_empty()
    assert BBox2(Vec2(0, 0), Vec2(1, 0)).is_empty()
    assert BBox2(Vec2(0, 0), Vec2(0, 1)).is_empty()


def test_grow():
    bb = BBox2(Vec2(-1, -1), Vec2(1, 1))

    bb2 = bb.grow(1, 2)
    assert bb2.center == bb.center, "should maintain center"
    assert bb2.size == bb.size + Vec2(1, 2), "should grow by the given units"

    bb2 = bb.grow(-1, -2)
    assert bb2.center == bb.center, "should maintain center"
    assert bb2.size == bb.size + Vec2(-1, -2), "should shrink by the given units"


def test_contains_point():
    bb = BBox2(Vec2(-1, -1), Vec2(1, 1))

    assert bb.contains_point(Vec2(0, 0))
    assert bb.contains_point(Vec2(1, 0))
    assert bb.contains_point(Vec2(-1, 0))
    assert bb.contains_point(Vec2(0, 1))
    assert bb.contains_point(Vec2(0, -1))

    assert not bb.contains_point(Vec2(1.1, 0))
    assert not bb.contains_point(Vec2(-1.1, 0))
    assert not bb.contains_point(Vec2(0, 1.1))
    assert not bb.contains_point(Vec2(0, -1.1))


def test_contains_bbox():
    bb = BBox2(Vec2(-1, -1), Vec2(1, 1))

    assert bb.contains_bbox(BBox2(Vec2(0, 0), Vec2(1, 1)))
    assert bb.contains_bbox(BBox2(Vec2(0, 0), Vec2(-1, 1)))
    assert bb.contains_bbox(BBox2(Vec2(0, 0), Vec2(-1, -1)))
    assert bb.contains_bbox(BBox2(Vec2(0, 0), Vec2(1, -1)))

    assert not bb.contains_bbox(BBox2(Vec2(0, 0), Vec2(2, 2)))
    assert not bb.contains_bbox(BBox2(Vec2(-3, -3), Vec2(0, 0)))


def test_constrain_point():
    bb = BBox2(Vec2(-1, -1), Vec2(1, 1))

    assert bb.constrain_point(Vec2(0, 0)) == Vec2(0, 0)
    assert bb.constrain_point(Vec2(1, 0)) == Vec2(1, 0)
    assert bb.constrain_point(Vec2(-1, 0)) == Vec2(-1, 0)
    assert bb.constrain_point(Vec2(0, 1)) == Vec2(0, 1)
    assert bb.constrain_point(Vec2(0, -1)) == Vec2(0, -1)

    assert bb.constrain_point(Vec2(2, 0)) == Vec2(1, 0)
    assert bb.constrain_point(Vec2(-2, 0)) == Vec2(-1, 0)
    assert bb.constrain_point(Vec2(0, 2)) == Vec2(0, 1)
    assert bb.constrain_point(Vec2(0, -2)) == Vec2(0, -1)

    assert bb.constrain_point(Vec2(2, 2)) == Vec2(1, 1)
    assert bb.constrain_point(Vec2(-2, 2)) == Vec2(-1, 1)
    assert bb.constrain_point(Vec2(-2, -2)) == Vec2(-1, -1)
    assert bb.constrain_point(Vec2(2, -2)) == Vec2(1, -1)


def test_operations():
    assert BBox2(Vec2(0, 0), Vec2(1, 1)) == BBox2(Vec2(0, 0), Vec2(1, 1))
    assert BBox2(Vec2(0, 0), Vec2(1, 1)) != BBox2(Vec2(0, 0), Vec2(1, 2))
    assert BBox2(Vec2(0, 0), Vec2(1, 1)) != BBox2(Vec2(0, 0), Vec2(2, 1))
    assert BBox2(Vec2(0, 0), Vec2(1, 1)) != BBox2(Vec2(1, 0), Vec2(1, 1))
    assert BBox2(Vec2(0, 0), Vec2(1, 1)) != BBox2(Vec2(0, 1), Vec2(1, 1))

    assert BBox2(Vec2(0, 0), Vec2(1, 1)) + BBox2(Vec2(1, 1), Vec2(2, 2)) == BBox2(Vec2(0, 0), Vec2(2, 2))

    assert len(BBox2(Vec2(0, 0), Vec2(1, 1))) == 2
    assert tuple(BBox2(Vec2(1, 2), Vec2(3, 4))) == (Vec2(1, 2), Vec2(3, 4))

    assert Vec2(0, 0) in BBox2(Vec2(-1, -1), Vec2(1, 1))
    assert Vec2(5, 5) not in BBox2(Vec2(-1, -1), Vec2(1, 1))


def test_transform():
    bb0 = BBox2(Vec2(0, 0), Vec2(1, 1))
    mat_i = Matrix3.create_identity()
    bb1 = bb0.transform(mat_i)
    assert bb1 == bb0

    mat_t = Matrix3.create_translation(10, 20)
    bb1 = bb0.transform(mat_t)
    assert bb1.start == Vec2(10, 20)
    assert bb1.end == Vec2(11, 21)

    mat_s = Matrix3.create_scale(2, 3)
    bb1 = bb0.transform(mat_s)
    assert bb1.start == Vec2(0, 0)
    assert bb1.end == Vec2(2, 3)

    mat_r = Matrix3.create_rotation(90)
    bb1 = bb0.transform(mat_r)
    assert bb1.start == Vec2(-1, 0)
    assert bb1.end == Vec2(0, 1)

    mat = Matrix3.create_translation(5, 5).scale(2, 2)
    bb1 = bb0.transform(mat)
    assert bb1.start == Vec2(5, 5)
    assert bb1.end == Vec2(7, 7)


def test_repr():
    a = BBox2((10, 42), (20, 54))
    repr_ = repr(a)
    assert repr_ == "BBox2(start=(10, 42), end=(20, 54))"

    rrepr = rich.pretty.pretty_repr(a)
    assert rrepr == "BBox2(start=(10.0, 42.0), end=(20.0, 54.0))"


def test_str_format():
    a = BBox2((10, 42), (20, 54))
    assert str(a) == f"{a}" == "BBox2((10, 42), (20, 54))"
    assert f"{a::l}" == "BBox2(start=(10, 42), end=(20, 54))"
    assert f"{a::s}" == "[(10, 42) → (20, 54)]"


def test_pydantic():
    bb = BBox2(Vec2(1, 2), Vec2(3, 4))
    adapter = TypeAdapter(BBox2)

    assert adapter.validate_python(((1, 2), (3, 4))) == bb
    assert adapter.validate_python(((1.0, 2.0), (3.0, 4.0))) == bb
    assert adapter.validate_python((("1", "2"), ("3", "4"))) == bb
    assert adapter.validate_json('[["1","2"],["3","4"]]') == bb
    assert adapter.validate_json("[[1,2],[3,4]]") == bb

    assert adapter.dump_json(bb) == b"[[1.0,2.0],[3.0,4.0]]"
