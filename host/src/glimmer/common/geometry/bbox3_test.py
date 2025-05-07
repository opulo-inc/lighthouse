# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from pydantic import TypeAdapter

from .bbox3 import BBox3
from .vec2 import Vec2
from .vec3 import Vec3


def test_construct():
    bb = BBox3(Vec3(0, 1, 2), Vec3(2, 3, 4))
    assert bb.x1 == bb.start.x == 0
    assert bb.y1 == bb.start.y == 1
    assert bb.z1 == bb.start.z == 2
    assert bb.x2 == bb.end.x == 2
    assert bb.y2 == bb.end.y == 3
    assert bb.z2 == bb.end.z == 4


def test_from_points():
    bb = BBox3.create_from_points(
        Vec3(-1, -1, -1),
        Vec3(0, 0, 0),
        Vec3(1, 1, 1),
        Vec3(0.5, 0.5, -0.5),
    )
    assert bb.x1 == -1
    assert bb.y1 == -1
    assert bb.z1 == -1
    assert bb.x2 == 1
    assert bb.y2 == 1
    assert bb.z2 == 1
    assert bb.w == 2
    assert bb.h == 2
    assert bb.d == 2


def test_combine():
    bb_q1 = BBox3(Vec3(0, 0, 0), Vec3(1, 1, 1))
    bb_q2 = BBox3(Vec3(0, 0, 0), Vec3(-1, 1, 1))
    bb_q3 = BBox3(Vec3(0, 0, 0), Vec3(-1, -1, -1))
    bb_q4 = BBox3(Vec3(0, 0, 0), Vec3(1, -1, -1))

    assert BBox3.create_combined(bb_q1) == bb_q1
    assert BBox3.create_combined(bb_q2) == bb_q2
    assert BBox3.create_combined(bb_q3) == bb_q3
    assert BBox3.create_combined(bb_q4) == bb_q4
    assert BBox3.create_combined(bb_q1, bb_q2) == BBox3(Vec3(-1, 1, 0), Vec3(1, 0, 1))
    assert BBox3.create_combined(bb_q2, bb_q3) == BBox3(Vec3(-1, 1, -1), Vec3(0, -1, 1))
    assert BBox3.create_combined(bb_q3, bb_q4) == BBox3(Vec3(-1, -1, -1), Vec3(1, 0, 0))
    assert BBox3.create_combined(bb_q4, bb_q1) == BBox3(Vec3(0, 1, -1), Vec3(1, -1, 1))


def test_props():
    bb = BBox3(Vec3(-1, -1, -1), Vec3(1, 1, 1))
    assert bb.start.x == bb.x1 == -1
    assert bb.start.y == bb.y1 == -1
    assert bb.start.z == bb.z1 == -1
    assert bb.end.x == bb.x2 == 1
    assert bb.end.y == bb.y2 == 1
    assert bb.end.z == bb.z2 == 1
    assert bb.center == Vec3(0, 0, 0)
    assert not bb.is_empty()

    assert BBox3(Vec3(0, 0, 0), Vec3(0, 0, 0)).is_empty()
    assert BBox3(Vec3(0, 0, 0), Vec3(1, 0, 0)).is_empty()
    assert BBox3(Vec3(0, 0, 0), Vec3(0, 1, 0)).is_empty()
    assert BBox3(Vec3(0, 0, 0), Vec3(0, 0, 1)).is_empty()
    assert BBox3(Vec3(0, 0, 0), Vec3(0, 1, 1)).is_empty()
    assert BBox3(Vec3(0, 0, 0), Vec3(1, 0, 1)).is_empty()
    assert BBox3(Vec3(0, 0, 0), Vec3(1, 1, 0)).is_empty()


def test_grow():
    bb = BBox3(Vec3(-1, -2, -3), Vec3(1, 2, 3))

    bb2 = bb.grow(1, 2, 3)
    assert bb2.center == bb.center, "should maintain center"
    assert bb2.size == bb.size + Vec3(1, 2, 3), "should grow by the given units"

    bb2 = bb.grow(-1, -2, -3)
    assert bb2.center == bb.center, "should maintain center"
    assert bb2.size == bb.size + Vec3(-1, -2, -3), "should shrink by the given units"


def test_contains_point():
    bb = BBox3(Vec3(-1, -1, -1), Vec3(1, 1, 1))

    assert bb.contains_point(Vec3(0, 0, 0))
    assert bb.contains_point(Vec3(1, 0, 0))
    assert bb.contains_point(Vec3(-1, 0, 0))
    assert bb.contains_point(Vec3(0, 1, 0))
    assert bb.contains_point(Vec3(0, -1, 0))
    assert bb.contains_point(Vec3(0, 0, 1))
    assert bb.contains_point(Vec3(0, 0, -1))
    assert bb.contains_point(Vec3(1, 1, 0))
    assert bb.contains_point(Vec3(1, 0, 1))
    assert bb.contains_point(Vec3(0, 1, 1))
    assert bb.contains_point(Vec3(-1, -1, 0))
    assert bb.contains_point(Vec3(-1, 0, -1))
    assert bb.contains_point(Vec3(0, -1, -1))

    assert not bb.contains_point(Vec3(1.1, 0, 0))
    assert not bb.contains_point(Vec3(-1.1, 0, 0))
    assert not bb.contains_point(Vec3(0, 1.1, 0))
    assert not bb.contains_point(Vec3(0, -1.1, 0))
    assert not bb.contains_point(Vec3(0, 0, 1.1))
    assert not bb.contains_point(Vec3(0, 0, -1.1))


def test_contains_bbox():
    bb = BBox3(Vec3(-1, -1, -1), Vec3(1, 1, 1))

    assert bb.contains_bbox(BBox3(Vec3(0, 0, 0), Vec3(1, 1, 1)))
    assert bb.contains_bbox(BBox3(Vec3(0, 0, 0), Vec3(-1, 1, 1)))
    assert bb.contains_bbox(BBox3(Vec3(0, 0, 0), Vec3(-1, -1, 1)))
    assert bb.contains_bbox(BBox3(Vec3(0, 0, 0), Vec3(1, -1, 1)))

    assert not bb.contains_bbox(BBox3(Vec3(0, 0, 0), Vec3(2, 2, 2)))
    assert not bb.contains_bbox(BBox3(Vec3(-3, -3, -3), Vec3(0, 0, 0)))


def test_constrain_point():
    bb = BBox3(Vec3(-1, -1, -1), Vec3(1, 1, 1))

    assert bb.constrain_point(Vec3(0, 0, 0)) == Vec3(0, 0, 0)
    assert bb.constrain_point(Vec3(1, 0, 1)) == Vec3(1, 0, 1)
    assert bb.constrain_point(Vec3(-1, 0, -1)) == Vec3(-1, 0, -1)
    assert bb.constrain_point(Vec3(0, 1, 0)) == Vec3(0, 1, 0)
    assert bb.constrain_point(Vec3(0, -1, 1)) == Vec3(0, -1, 1)

    assert bb.constrain_point(Vec3(2, 0, 0)) == Vec3(1, 0, 0)
    assert bb.constrain_point(Vec3(-2, 0, 2)) == Vec3(-1, 0, 1)
    assert bb.constrain_point(Vec3(0, 2, -2)) == Vec3(0, 1, -1)
    assert bb.constrain_point(Vec3(0, -2, 2)) == Vec3(0, -1, 1)

    assert bb.constrain_point(Vec3(2, 2, 2)) == Vec3(1, 1, 1)
    assert bb.constrain_point(Vec3(-2, 2, -2)) == Vec3(-1, 1, -1)
    assert bb.constrain_point(Vec3(-2, -2, 2)) == Vec3(-1, -1, 1)
    assert bb.constrain_point(Vec3(2, -2, -2)) == Vec3(1, -1, -1)


def test_constrain_point_2d():
    bb = BBox3(Vec3(-1, -1, -1), Vec3(1, 1, 1))

    assert bb.constrain_point(Vec2(0, 0)) == Vec2(0, 0)
    assert bb.constrain_point(Vec2(1, 0)) == Vec2(1, 0)
    assert bb.constrain_point(Vec2(0, 1)) == Vec2(0, 1)
    assert bb.constrain_point(Vec2(1, 1)) == Vec2(1, 1)
    assert bb.constrain_point(Vec2(2, 2)) == Vec2(1, 1)


def test_constrain_scalar():
    bb = BBox3(Vec3(-1, -2, -3), Vec3(1, 2, 3))

    assert bb.constrain_scalar(0, -4) == -1
    assert bb.constrain_scalar(0, 4) == 1
    assert bb.constrain_scalar(1, -4) == -2
    assert bb.constrain_scalar(1, 4) == 2
    assert bb.constrain_scalar(2, -4) == -3
    assert bb.constrain_scalar(2, 4) == 3


def test_operations():
    assert BBox3(Vec3(0, 0, 0), Vec3(1, 1, 1)) == BBox3(Vec3(0, 0, 0), Vec3(1, 1, 1))
    assert BBox3(Vec3(0, 0, 0), Vec3(1, 1, 1)) != BBox3(Vec3(0, 0, 0), Vec3(1, 2, 3))
    assert BBox3(Vec3(0, 0, 0), Vec3(1, 1, 1)) != BBox3(Vec3(0, 0, 0), Vec3(2, 1, 0))
    assert BBox3(Vec3(0, 0, 0), Vec3(1, 1, 1)) != BBox3(Vec3(1, 0, 0), Vec3(1, 1, 1))
    assert BBox3(Vec3(0, 0, 0), Vec3(1, 1, 1)) != BBox3(Vec3(0, 1, 0), Vec3(1, 1, 0))

    assert BBox3(Vec3(0, 0, 0), Vec3(1, 1, 1)) + BBox3(Vec3(1, 1, 1), Vec3(2, 2, 2)) == BBox3(
        Vec3(0, 0, 0), Vec3(2, 2, 2)
    )

    assert len(BBox3(Vec3(0, 0, 0), Vec3(1, 1, 1))) == 2
    assert tuple(BBox3(Vec3(1, 2, 3), Vec3(3, 4, 5))) == (Vec3(1, 2, 3), Vec3(3, 4, 5))

    assert Vec3(0, 0, 0) in BBox3(Vec3(-1, -1, -1), Vec3(1, 1, 1))
    assert Vec3(5, 5, 5) not in BBox3(Vec3(-1, -1, -1), Vec3(1, 1, 1))


def test_pydantic():
    bb = BBox3(Vec3(1, 2, 3), Vec3(3, 4, 5))
    adapter = TypeAdapter(BBox3)

    assert adapter.validate_python(((1, 2, 3), (3, 4, 5))) == bb
    assert adapter.validate_python(((1.0, 2.0, 3.0), (3.0, 4.0, 5.0))) == bb
    assert adapter.validate_python((("1", "2", "3"), ("3", "4", "5"))) == bb
    assert adapter.validate_json('[["1","2","3"],["3","4","5"]]') == bb
    assert adapter.validate_json("[[1,2,3],[3,4,5]]") == bb

    assert adapter.dump_json(bb) == b"[[1.0,2.0,3.0],[3.0,4.0,5.0]]"
