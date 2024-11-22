# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest
from pydantic import TypeAdapter

from .angle import Angle
from .matrix3 import Matrix3
from .vec2d import Vec2D


def test_construct_and_iter():
    m = Matrix3(0, 1, 2, 3, 4, 5)
    assert list(m) == [0, 1, 2, 3, 4, 5]


def test_identity():
    m = Matrix3.identity()
    assert list(m) == [1, 0, 0, 0, 1, 0]

    assert m @ m == m
    assert (m @ Vec2D(100, -100)) == Vec2D(100, -100)


def test_translation():
    m = Matrix3.translation(100, -100)
    assert list(m) == [1, 0, 100, 0, 1, -100]

    assert (m @ Vec2D(100, -100)) == Vec2D(200, -200)


def test_scaling():
    m = Matrix3.scaling(2, -2)

    assert list(m) == [2, 0, 0, 0, -2, 0]

    assert (m @ Vec2D(100, -100)) == Vec2D(200, 200)


def test_rotation():
    m = Matrix3.rotation(Angle.from_degrees(90))

    assert (m @ Vec2D(100, 0)) == pytest.approx(Vec2D(0, -100))


def test_inverse():
    m = Matrix3.translation(-100, 100)
    mi = m.inverse()

    assert m @ mi == Matrix3.identity()


def test_matmul_identity():
    i = Matrix3.identity()
    t = Matrix3.translation(-100, 100)
    s = Matrix3.scaling(2, -2)
    r = Matrix3.rotation(Angle.from_degrees(90))

    assert i @ t == t
    assert t @ i == t
    assert i @ s == s
    assert s @ i == s
    assert i @ r == r
    assert r @ i == r


def test_matmul_same_type():
    t1 = Matrix3.translation(100, 100)
    t2 = Matrix3.translation(-100, -100)
    assert t1 @ t2 == Matrix3.identity()

    s1 = Matrix3.scaling(2, 2)
    s2 = Matrix3.scaling(0.5, 0.5)
    assert s1 @ s2 == Matrix3.identity()

    r1 = Matrix3.rotation(Angle.from_degrees(90))
    r2 = Matrix3.rotation(Angle.from_degrees(-90))
    assert r1 @ r2 == Matrix3.identity()


def test_matmul_combination():
    t1 = Matrix3.translation(100, 100)
    s1 = Matrix3.scaling(2, 4)

    print(t1 @ s1)
    print(s1 @ t1)

    assert (s1 @ t1) @ Vec2D(0, 0) == Vec2D(200, 400)


def test_column_major():
    m = Matrix3(0, 1, 2, 3, 4, 5)
    assert m.to_column_major() == [0, 3, 1, 4, 2, 5]


def test_pydantic():
    m = Matrix3.identity()
    adapter = TypeAdapter(Matrix3)

    assert adapter.validate_python((1, 0, 0, 0, 1, 0)) == m
    assert adapter.validate_python((1.0, 0.0, 0.0, 0.0, 1.0, 0.0)) == m
    assert adapter.validate_python(("1", "0", "0", "0", "1", "0")) == m
    assert adapter.validate_json("[1,0,0,0,1,0]") == m
    assert adapter.validate_json('["1","0","0","0","1","0"]') == m

    assert adapter.dump_json(m) == b"[1.0,0.0,0.0,0.0,1.0,0.0]"
