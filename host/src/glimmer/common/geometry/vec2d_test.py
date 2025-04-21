# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import Any

import pydantic
import pytest
import rich.pretty
from pydantic import TypeAdapter

from .angle import Angle
from .vec2d import Vec2D


def test_metaclass():
    v = Vec2D(1, 2)
    assert Vec2D(v) is v, "should not create a new instance"
    assert Vec2D(2, 3) is not v, "should create a new instance"


def test_construct():
    v = Vec2D(1, 2)
    assert v.x == 1
    assert v.y == 2

    v = Vec2D(1.2, 2.3)
    assert v.x == 1.2
    assert v.y == 2.3


def test_create():
    assert Vec2D((1, 2)) == (1, 2)
    assert Vec2D([1, 2]) == (1, 2)
    assert Vec2D(1, 2) == (1, 2)
    assert Vec2D(Vec2D(1, 2)) == (1, 2)

    # Degenerate cases

    # NOTE: This is not currently treated as an error, but maybe it should be?
    assert Vec2D((1, 2), 3) == (1, 2)

    with pytest.raises(ValueError, match="expects"):
        Vec2D(1)

    with pytest.raises(ValueError, match="expects"):
        Vec2D([1, 2, 3])


@pytest.mark.parametrize(
    ("x", "y", "mag"),
    [
        (0, 0, 0),
        (1, 0, 1),
        (0, 1, 1),
        (-1, 0, 1),
        (0, -1, 1),
        (2, 0, 2),
    ],
)
def test_magnitude(x, y, mag):
    v = Vec2D(x, y)
    assert v.magnitude() == pytest.approx(mag)


@pytest.mark.parametrize(
    ("x1", "y1", "x2", "y2"),
    [
        # Left -> Up
        (1, 0, 0, 1),
        # Up -> Right
        (0, 1, -1, 0),
        # Right -> Down
        (-1, 0, 0, -1),
        # Down -> Left,
        (0, -1, 1, 0),
    ],
)
def test_normal(x1, y1, x2, y2):
    a = Vec2D(x1, y1)
    b = Vec2D(x2, y2)
    assert a.normal() == b


@pytest.mark.parametrize(
    ("x", "y", "degs"),
    [
        (1, 0, 0),
        (0, 1, 90),
        (-1, 0, 180),
        (0, -1, -90),
    ],
)
def test_angle(x, y, degs):
    v = Vec2D(x, y)
    a = v.angle()
    assert round(a.degrees) == degs


def test_scale():
    a = Vec2D(1, 1)
    b = Vec2D(0.5, 2)
    c = a.scale(b)

    assert c.x == 0.5
    assert c.y == 2


def test_rotate():
    a = Vec2D(1, 0)
    assert a.rotate(Angle(degrees=90)) == (0, 1)
    assert a.rotate(Angle(degrees=180)) == (-1, 0)
    assert a.rotate(Angle(degrees=270)) == (0, -1)
    assert a.rotate(Angle(degrees=360)) == (1, 0)


def test_operations():
    assert Vec2D(0, 0) == Vec2D(0, 0)
    assert Vec2D(0, 1) != Vec2D(0, 0)
    assert Vec2D(1, 0) != Vec2D(0, 0)
    assert -Vec2D(1, 1) == Vec2D(-1, -1)
    assert Vec2D(1, 2) + Vec2D(3, 4) == Vec2D(4, 6)
    assert Vec2D(1, 2) - Vec2D(3, 4) == Vec2D(-2, -2)
    assert tuple(Vec2D(1, 2)) == (1, 2)
    assert Vec2D(1, 1).is_close((1, 1))
    assert not Vec2D(1, 1).is_close((2, 2))
    assert Vec2D(1, 2) == (1, 2)
    assert Vec2D(1, 2) != (1,)
    assert Vec2D(1, 2) != (1, 2, 3)
    assert hash(Vec2D(1, 1)) == hash(Vec2D(1, 1))
    assert hash(Vec2D(1, 1)) != hash(Vec2D(0, 0))


def test_repr():
    a = Vec2D(10, 42)

    repr_ = repr(a)
    assert repr_ == "Vec2D(10, 42)"

    rrepr = rich.pretty.pretty_repr(a)
    assert rrepr == "Vec2D(10.0, 42.0)"


def test_str_format():
    a = Vec2D(10, 142.12345123924)
    assert str(a) == f"{a}" == "Vec2D(10, 142.1235)"
    assert f"{a::l}" == "Vec2D(10, 142.123451)"
    assert f"{a::s}" == "(10, 142.12)"
    assert f"{a:>10.3v:s}" == "(        10,    142.123)"
    assert f"{a::x}" == "(10, 142.1235)"


def test_pydantic():
    v = Vec2D(1, 2)
    adapter = TypeAdapter(Vec2D)

    assert adapter.validate_python((1, 2)) == v
    assert adapter.validate_python((1.0, 2.0)) == v
    assert adapter.validate_python(("1", "2")) == v
    assert adapter.validate_json('["1","2"]') == v
    assert adapter.validate_json("[1,2]") == v

    assert adapter.dump_json(v) == b"[1.0,2.0]"


def test_pydantic_as_any_field():
    class HasVec2D(pydantic.BaseModel):
        vec: Any = Vec2D(1, 2)

    val = HasVec2D()

    assert val.model_dump_json() == '{"vec":[1.0,2.0]}'
