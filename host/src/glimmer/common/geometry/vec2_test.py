# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from dataclasses import dataclass, field
from typing import Any

import pydantic
import pytest
from pydantic import TypeAdapter

from .angle import Angle
from .vec2 import Vec2


def test_metaclass():
    v = Vec2(1, 2)
    assert Vec2(v) is v, "should not create a new instance"
    assert Vec2(2, 3) is not v, "should create a new instance"


def test_construct():
    v = Vec2()
    assert v.x == 0
    assert v.y == 0

    v = Vec2.zero()
    assert v.x == 0
    assert v.y == 0

    v = Vec2(1, 2)
    assert v.x == 1
    assert v.y == 2

    v = Vec2(1.2, 2.3)
    assert v.x == 1.2
    assert v.y == 2.3


def test_create():
    assert Vec2((1, 2)) == (1, 2)
    assert Vec2([1, 2]) == (1, 2)
    assert Vec2(1, 2) == (1, 2)
    assert Vec2(Vec2(1, 2)) == (1, 2)

    # Degenerate cases

    # NOTE: This is not currently treated as an error, but maybe it should be?
    assert Vec2((1, 2), 3) == (1, 2)

    with pytest.raises(ValueError, match="expects"):
        Vec2(1)

    with pytest.raises(ValueError, match="expects"):
        Vec2([1, 2, 3])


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
    v = Vec2(x, y)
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
    a = Vec2(x1, y1)
    b = Vec2(x2, y2)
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
    v = Vec2(x, y)
    a = v.angle()
    assert round(a.degrees) == degs


def test_scale():
    a = Vec2(1, 1)
    b = Vec2(0.5, 2)
    c = a.scale(b)

    assert c.x == 0.5
    assert c.y == 2


def test_rotate():
    a = Vec2(1, 0)
    assert a.rotate(Angle(degrees=90)) == (0, 1)
    assert a.rotate(Angle(degrees=180)) == (-1, 0)
    assert a.rotate(Angle(degrees=270)) == (0, -1)
    assert a.rotate(Angle(degrees=360)) == (1, 0)


def test_operations():
    assert Vec2(0, 0) == Vec2(0, 0)
    assert Vec2(0, 1) != Vec2(0, 0)
    assert Vec2(1, 0) != Vec2(0, 0)
    assert -Vec2(1, 1) == Vec2(-1, -1)
    assert Vec2(1, 2) + Vec2(3, 4) == Vec2(4, 6)
    assert Vec2(1, 2) - Vec2(3, 4) == Vec2(-2, -2)
    assert tuple(Vec2(1, 2)) == (1, 2)
    assert Vec2(1, 1).is_close((1, 1))
    assert not Vec2(1, 1).is_close((2, 2))
    assert Vec2(1, 2) == (1, 2)
    assert Vec2(1, 2) != (1,)
    assert Vec2(1, 2) != (1, 2, 3)
    assert hash(Vec2(1, 1)) == hash(Vec2(1, 1))
    assert hash(Vec2(1, 1)) != hash(Vec2(0, 0))


def test_repr():
    a = Vec2(10, 42)

    repr_ = repr(a)
    assert repr_ == "Vec2(10, 42)"


def test_str_format():
    a = Vec2(10, 142.12345123924)
    assert str(a) == f"{a}" == "Vec2(10, 142.1235)"
    assert f"{a::l}" == "Vec2(10, 142.123451)"
    assert f"{a::s}" == "(10, 142.12)"
    assert f"{a:>10.3v:s}" == "(        10,    142.123)"
    assert f"{a::x}" == "(10, 142.1235)"


def test_pydantic():
    v = Vec2(1, 2)
    adapter = TypeAdapter(Vec2)

    assert adapter.validate_python(v) == v
    assert adapter.validate_python(v) is v, "should not create a new instance"
    assert adapter.validate_python((1, 2)) == v
    assert adapter.validate_python((1.0, 2.0)) == v
    assert adapter.validate_python(("1", "2")) == v
    assert adapter.validate_json('["1","2"]') == v
    assert adapter.validate_json("[1,2]") == v

    assert adapter.dump_json(v) == b"[1.0,2.0]"


def test_pydantic_as_any_field():
    class HasVec2(pydantic.BaseModel):
        vec: Any = Vec2(1, 2)

    val = HasVec2()

    assert val.model_dump_json() == '{"vec":[1.0,2.0]}'


def test_as_dataclass_field():
    @dataclass
    class DataclassWithVec2Fields:
        with_default_zero: Vec2 = Vec2()
        with_default_value: Vec2 = Vec2(2, 3)
        with_field_default_zero: Vec2 = field(default=Vec2())
        with_field_default_value: Vec2 = field(default=Vec2(2, 3))

    inst1 = DataclassWithVec2Fields()

    assert inst1.with_default_zero == Vec2()
    assert inst1.with_default_value == Vec2(2, 3)
    assert inst1.with_field_default_zero == Vec2()
    assert inst1.with_field_default_value == Vec2(2, 3)

    inst2 = DataclassWithVec2Fields(
        with_default_zero=Vec2(1, 2),
    )

    assert inst2.with_default_zero == Vec2(1, 2)
    assert inst1.with_default_zero == Vec2()
