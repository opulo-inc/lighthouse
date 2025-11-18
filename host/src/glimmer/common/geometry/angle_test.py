# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import math

import pytest
import rich.pretty
from pydantic import TypeAdapter

from .angle import Angle


def test_metaclass():
    a = Angle(radians=3.14)
    assert Angle(radians=a) is a, "should not create a new instance"
    assert Angle(radians=100) is not a, "should create a new instance"

    b = Angle(degrees=180)
    assert Angle(degrees=b) is b, "should not create a new instance"
    assert Angle(degrees=3) is not b, "should create a new instance"

    assert Angle(radians=b) is b
    assert Angle(degrees=a) is a


def test_construct_zero():
    assert Angle().degrees == 0
    assert Angle().radians == 0
    assert Angle.zero() == Angle()


def test_construct_radians():
    assert Angle(radians=0).radians == 0
    assert Angle(radians=3).radians == 3
    assert Angle(radians=3.14).radians == 3.14


@pytest.mark.parametrize(
    ("degs", "rads"),
    [
        (0, 0),
        (180, math.pi),
        (360, math.tau),
    ],
)
def test_construct_degrees(degs, rads):
    assert Angle(degrees=degs).radians == pytest.approx(rads)


@pytest.mark.parametrize(
    ("rads", "degs"),
    [
        (0, 0),
        (math.pi, 180),
        (math.tau, 360),
        (-math.pi, -180),
        (-math.tau, -360),
    ],
)
def test_reciprocal_construction(rads, degs):
    a = Angle(radians=rads)
    b = Angle(degrees=degs)
    assert a.degrees == degs
    assert b.radians == pytest.approx(rads)


@pytest.mark.parametrize(
    ("degs", "turns"),
    [
        (0, 0),
        (90, 0.25),
        (180, 0.5),
        (270, 0.75),
        (360, 1),
        (-360, -1),
        (360 * 2, 2),
    ],
)
def test_turns(degs, turns):
    a = Angle(degrees=degs)
    assert a.turns == turns
    b = a.as_radians()
    assert b.turns == turns


@pytest.mark.parametrize(
    ("degs", "expected"),
    [
        (0, 0),
        (180, 180),
        (360, 0),
        (361, 1),
        (-1, 359),
        (-180, 180),
        (-359, 1),
        (-360, 0),
        (360 * 10 + 20, 20),
    ],
)
def test_normalize(degs, expected):
    a = Angle(degrees=degs).normalize()
    assert round(a.degrees) == expected

    b = Angle(degrees=degs).as_radians().normalize()
    assert round(b.degrees) == expected


@pytest.mark.parametrize(
    ("degs", "expected"),
    [
        (0, 0),
        (180, 180),
        (360, 0),
        (361, 1),
        (-1, -1),
        (-90, -90),
        (-180, -180),
        (-360, 0),
        (-270, 90),
        (270, -90),
    ],
)
def test_normalize_180(degs, expected):
    a = Angle(degrees=degs).normalize_180()
    assert round(a.degrees) == expected

    b = Angle(degrees=degs).as_radians().normalize_180()
    assert round(b.degrees) == expected


@pytest.mark.parametrize(
    ("degs", "expected"),
    [
        (0, 0),
        (90, 90),
        (-90, -90),
        (45, 45),
        (-45, -45),
        (180, 0),
        (-180, 0),
        (270, 90),
        (-270, -90),
    ],
)
def test_normalize_90(degs, expected):
    a = Angle(degrees=degs).normalize_90()
    assert round(a.degrees) == expected

    b = Angle(degrees=degs).as_radians().normalize_90()
    assert round(b.degrees) == expected


@pytest.mark.parametrize(
    ("degs", "expected"),
    [
        (0, 0),
        (45, 45),
        (-45, -45),
        (90, 0),
        (135, 45),
        (100, 10),
        (180, 0),
        (270, 0),
    ],
)
def test_normalize_45(degs, expected):
    a = Angle(degrees=degs).normalize_45()
    assert round(a.degrees) == expected

    b = Angle(degrees=degs).as_radians().normalize_45()
    assert round(b.degrees) == expected


@pytest.mark.parametrize(
    ("degs", "expected"),
    [
        (0, 0),
        (360, 0),
        (180, 180),
        (90, 270),
        (270, 90),
        (45, 315),
        (315, 45),
        (135, 225),
        (225, 135),
    ],
)
def test_flip(degs, expected):
    a = Angle(degrees=degs).flip().normalize()
    assert round(a.degrees) == expected

    b = Angle(degrees=degs).as_radians().flip().normalize()
    assert round(b.degrees) == expected


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        (0, 10, 10),
        (0, 350, -10),
        (90, 0, -90),
        (180, 90, -90),
        (90, 180, 90),
        (360 * 4, 0, 0),
        (360 * 4 + 10, 11, 1),
        (79, 90, 11),
    ],
)
def test_distance(start, end, expected):
    a = Angle(degrees=start)
    b = Angle(degrees=end)
    assert a.distance(b).degrees == pytest.approx(expected, rel=1e-3)

    a = Angle(degrees=start).as_radians()
    b = Angle(degrees=end).as_radians()
    assert a.distance(b).degrees == pytest.approx(expected, rel=1e-3)

    a = Angle(degrees=start).as_radians()
    b = Angle(degrees=end)
    assert a.distance(b).degrees == pytest.approx(expected, rel=1e-3)

    a = Angle(degrees=start)
    b = Angle(degrees=end).as_radians()
    assert a.distance(b).degrees == pytest.approx(expected, rel=1e-3)


def test_operations_degrees():
    assert Angle(degrees=0) == Angle(degrees=0)
    assert Angle(degrees=1) != Angle(degrees=0)
    assert Angle(degrees=1) + Angle(degrees=2) == Angle(degrees=3)
    assert Angle(degrees=3) - Angle(degrees=1) == Angle(degrees=2)
    assert Angle(degrees=0) < Angle(degrees=1)
    assert not Angle(degrees=0) > Angle(degrees=1)
    assert Angle(degrees=1) > Angle(degrees=0)
    assert not Angle(degrees=1) < Angle(degrees=0)
    assert hash(Angle(degrees=1)) == hash(Angle(degrees=1))
    assert hash(Angle(degrees=1)) != hash(Angle(degrees=0))


def test_operations_radians():
    assert Angle(radians=0) == Angle(radians=0)
    assert Angle(radians=1) != Angle(radians=0)
    assert Angle(radians=1) + Angle(radians=2) == Angle(radians=3)
    assert Angle(radians=3) - Angle(radians=1) == Angle(radians=2)
    assert Angle(radians=0) < Angle(radians=1)
    assert not Angle(radians=0) > Angle(radians=1)
    assert Angle(radians=1) > Angle(radians=0)
    assert not Angle(radians=1) < Angle(radians=0)
    assert hash(Angle(radians=1)) == hash(Angle(radians=1))
    assert hash(Angle(radians=1)) != hash(Angle(radians=0))


def test_repr():
    a = Angle(degrees=90)
    rrepr = rich.pretty.pretty_repr(a)
    repr_ = repr(a)
    assert rrepr == repr_ == "Angle(degrees=90)"

    a = Angle(radians=3.14)
    rrepr = rich.pretty.pretty_repr(a)
    repr_ = repr(a)
    assert rrepr == repr_ == "Angle(radians=3.14)"


def test_str_format():
    a = Angle(degrees=90)
    assert f"{a}" == "Angle(90 deg)"
    assert f"{a:0.2f}" == "Angle(90.00 deg)"
    assert f"{a::l}" == "Angle(degrees=90)"
    assert f"{a::h}" == "Angle(90 deg)"
    assert f"{a::hx}" == "90 deg"
    assert f"{a::s}" == "90°"

    a = Angle(radians=math.pi / 2)
    assert f"{a}" == "Angle(1.5708 rad)"
    assert f"{a:0.2f}" == "Angle(1.57 rad)"
    assert f"{a::l}" == "Angle(radians=1.570796)"
    assert f"{a::h}" == "Angle(90 deg)"  # human formatting forces degrees
    assert f"{a::hx}" == "90 deg"
    assert f"{a::s}" == "1.57rad"


def test_pydantic():
    a = Angle(degrees=3)
    adapter = TypeAdapter(Angle)

    assert adapter.validate_python(a) == a
    assert adapter.validate_python(3) == a
    assert adapter.validate_python(3.0) == a
    assert adapter.validate_python("3") == a
    assert adapter.validate_json('"3"') == a
    assert adapter.validate_json("3") == a
    assert adapter.validate_json("3.14") == Angle(degrees=3.14)

    assert adapter.dump_json(a) == b"3"
    assert adapter.dump_python(a) == 3

    assert adapter.json_schema() == dict(type="number", description="angle in degrees")
