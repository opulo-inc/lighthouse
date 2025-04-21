# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import numpy as np

from .circle import Circle
from .matrix3 import Matrix3
from .vec2 import Vec2


def test_metaclass():
    c = Circle(1, 2, 3)
    assert Circle(c) is c, "should not create a new instance"
    assert Circle(2, 3, 4) is not c, "should create a new instance"


def test_creation():
    c1 = Circle(1, 2, 3)
    assert c1.x == 1
    assert c1.y == 2
    assert c1.r == 3

    c2 = Circle((4, 5, 6))
    assert c2.x == 4
    assert c2.y == 5
    assert c2.r == 6

    c3 = Circle(np.array([7, 8, 9]))
    assert c3.x == 7
    assert c3.y == 8
    assert c3.r == 9


def test_circle_properties():
    c = Circle(1, 2, 3)
    assert c.radius == c.r == 3
    assert c.diameter == c.d == 6
    assert c.xy == c.center == Vec2(1, 2)


def test_circle_is_empty():
    c1 = Circle(1, 2, 0)
    assert c1.is_empty()

    c2 = Circle(1, 2, 3)
    assert not c2.is_empty()


def test_circle_contains_point():
    c = Circle(0, 0, 5)
    # inside
    assert c.contains_point((5, 0))
    assert c.contains_point((-5, 0))
    assert c.contains_point((0, 5))
    assert c.contains_point((0, -5))
    assert c.contains_point((3, 4))
    # outside
    assert not c.contains_point(Vec2(6, 0))


def test_circle_contains_circle():
    c1 = Circle(0, 0, 5)

    # fully contained
    c2 = Circle(1, 1, 2)
    assert c1.contains_circle(c2)

    # overlapping but not fully contained
    c3 = Circle(5, 0, 1)
    assert not c1.contains_circle(c3)

    # fully outside
    c4 = Circle(10, 0, 1)
    assert not c1.contains_circle(c4)


def test_circle_transform():
    c0 = Circle(1, 2, 3)
    matrix = Matrix3.create_translation(2, 3).scale(2)
    c1 = c0.transform(matrix)

    assert c1.x == 4
    assert c1.y == 7
    assert c1.r == 6


def test_circle_equality():
    c1 = Circle(1, 2, 3)
    c2 = Circle(1, 2, 3)
    c3 = Circle(4, 5, 6)

    assert c1 == c2
    assert c1 != c3

    assert c1 == (1, 2, 3)
    assert c1 == [1, 2, 3]
    assert c1 != (2, 3, 4)
    assert c1 != [2, 3, 4]
    assert c1 != [1]
    assert c1 == np.array([1, 2, 3])
    assert c1 != np.array([2, 3, 4])
    assert c1 != np.array([1])


def test_circle_hash():
    c1 = Circle(1, 2, 3)
    c2 = Circle(1, 2, 3)
    c3 = Circle(4, 5, 6)

    assert hash(c1) == hash(c2)
    assert hash(c1) != hash(c3)


def test_circle_iteration():
    c = Circle(1, 2, 3)
    assert list(c) == [1, 2, 3]


def test_format():
    c = Circle(1, 2, 3)

    assert f"{c}" == "Circle(1, 2, r=3)"
    assert f"{c::d}" == "Circle(1, 2, d=6)"
    assert f"{c::l}" == "Circle(x=1, y=2, radius=3)"
    assert f"{c::dl}" == "Circle(x=1, y=2, diameter=6)"
    assert f"{c::s}" == "(1, 2, r3)"
    assert f"{c::ds}" == "(1, 2, ⌀6)"
