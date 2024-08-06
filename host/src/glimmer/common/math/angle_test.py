# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import math

import pytest
from pydantic import TypeAdapter

from ._internal import D
from .angle import Angle

TWO_PLACES = D("1.00")


def test_construct():
    assert Angle(0).radians == D(0)
    assert Angle(3).radians == D(3)
    assert Angle(3.14).radians == D(3.14)
    assert Angle("3.14").radians == D("3.14")


@pytest.mark.parametrize(
    ("degs", "rads"),
    [
        (0, 0),
        (180, math.pi),
        (360, math.tau),
    ],
)
def test_from_degrees(degs, rads):
    assert Angle.from_degrees(degrees=degs).radians.quantize(TWO_PLACES) == D(rads).quantize(TWO_PLACES)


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
def test_degrees(rads, degs):
    a = Angle(rads)
    assert a.degrees.quantize(D("1")) == degs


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
    a = Angle.from_degrees(degs)
    assert a.turns.quantize(TWO_PLACES) == turns


@pytest.mark.parametrize(
    ("degs", "expected"),
    [
        (0, 0),
        (180, 180),
        (360, 0),
        (361, 1),
        (-1, 359),
        (-180, 180),
        (-360, 360),
        (360 * 10 + 20, 20),
    ],
)
def test_normalized(degs, expected):
    a = Angle.from_degrees(degs).normalized()
    assert round(a.degrees) == expected


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        (0, 10, 10),
        (0, 350, -10),
        (90, 0, -90),
        (180, 90, -90),
        (90, 180, 90),
        (360 * 4, 0, 0),
        (360 * 4 + 10, 11, 1),
    ],
)
def test_distance(a, b, expected):
    a = Angle.from_degrees(a)
    b = Angle.from_degrees(b)

    assert a.distance(b).degrees.quantize(TWO_PLACES) == expected


def test_operations():
    assert Angle(0) == Angle(0)
    assert Angle(1) != Angle(0)
    assert Angle(1) + Angle(2) == Angle(3)
    assert Angle(3) - Angle(1) == Angle(2)
    assert Angle(0) < Angle(1)
    assert not Angle(0) > Angle(1)
    assert Angle(1) > Angle(0)
    assert not Angle(1) < Angle(0)


def test_pydantic():
    a = Angle(3)
    adapter = TypeAdapter(a)

    assert adapter.validate_python(3) == a
    assert adapter.validate_python(3.0) == a
    assert adapter.validate_python("3") == a
    assert adapter.validate_json('"3"') == a
    assert adapter.validate_json("3") == a

    assert adapter.dump_json(a) == b'"3"'
