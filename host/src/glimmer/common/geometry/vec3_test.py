# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest
from pydantic import TypeAdapter

from .vec2 import Vec2
from .vec3 import Vec3

# NOTE: there's not that many tests for Vec3 since it has limited functionality and all of it is provided by VecBase.


def test_metaclass():
    v = Vec3(1, 2, 3)
    assert Vec3(v) is v, "should not create a new instance"
    assert Vec3(2, 3, 4) is not v, "should create a new instance"


def test_basics():
    v = Vec3(1, 2, 3)
    assert v.x == 1
    assert v.y == 2
    assert v.z == 3

    assert len(v) == 3
    assert list(v) == [1, 2, 3]


def test_create():
    assert Vec3() == (0, 0, 0)
    assert Vec3.zero() == (0, 0, 0)

    assert Vec3((1, 2, 3)) == (1, 2, 3)
    assert Vec3([1, 2, 3]) == (1, 2, 3)
    assert Vec3(1, 2, 3) == (1, 2, 3)
    assert Vec3(Vec3(1, 2, 3)) == (1, 2, 3)

    assert Vec3((1, 2), 3) == (1, 2, 3)
    assert Vec3([1, 2], 3) == (1, 2, 3)
    assert Vec3(Vec2(1, 2), 3) == (1, 2, 3)

    # Degenerate cases

    with pytest.raises(ValueError, match="expects"):
        Vec3([1, 2])
    with pytest.raises(ValueError, match="expects"):
        Vec3((1, 20))


def test_ops_with_vec2():
    v = Vec3(1, 2, 3)

    assert v.xy == (1, 2)
    assert v.yz == (2, 3)
    assert v.xz == (1, 3)

    assert v + Vec2(1, 2) == Vec3(2, 4, 3)
    assert v - Vec2(1, 2) == Vec3(0, 0, 3)
    assert Vec2(1, 2) + v == Vec2(2, 4)
    assert Vec2(1, 2) - v == Vec2(0, 0)


def test_pydantic():
    v = Vec3(1, 2, 3)
    adapter = TypeAdapter(Vec3)

    assert adapter.validate_python((1, 2, 3)) == v
    assert adapter.validate_python((1.0, 2.0, 3.0)) == v
    assert adapter.validate_python(("1", "2", "3")) == v
    assert adapter.validate_json('["1","2","3"]') == v
    assert adapter.validate_json("[1,2,3]") == v

    assert adapter.dump_json(v) == b"[1.0,2.0,3.0]"
