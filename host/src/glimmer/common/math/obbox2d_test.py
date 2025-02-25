# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import rich.pretty

from .angle import Angle
from .obbox2d import OBBox2D


def test_construct():
    bb = OBBox2D((100, 100), (50, 100), Angle(degrees=90))

    assert bb.center == (100, 100)
    assert bb.size == (50, 100)
    assert bb.rotation.degrees == 90


def test_corners():
    bb = OBBox2D((42, 52), (10, 20), Angle(degrees=0))

    assert bb.top_left == (42 - 5, 52 - 10)
    assert bb.top_right == (42 + 5, 52 - 10)
    assert bb.bottom_left == (42 - 5, 52 + 10)
    assert bb.bottom_right == (42 + 5, 52 + 10)

    # Rotated 90 degrees, so top left becomes top right and so on.
    bb = OBBox2D((42, 52), (10, 20), Angle(degrees=90))
    assert bb.top_left == (42 + 10, 52 - 5)
    assert bb.top_right == (42 + 10, 52 + 5)
    assert bb.bottom_left == (42 - 10, 52 - 5)
    assert bb.bottom_right == (42 - 10, 52 + 5)


def test_bbox2d():
    obb = OBBox2D((42, 52), (10, 20), Angle(degrees=0))
    abb = obb.bbox2d
    assert abb.start == (42 - 5, 52 - 10)
    assert abb.end == (42 + 5, 52 + 10)

    obb = OBBox2D((42, 52), (10, 20), Angle(degrees=90))
    abb = obb.bbox2d
    assert abb.start == (42 - 10, 52 - 5)
    assert abb.end == (42 + 10, 52 + 5)


def test_swap_dimensions():
    bb0 = OBBox2D((42, 52), (50, 10), Angle(degrees=0))
    bb_swap_1 = bb0.swap_dimensions()
    bb_swap_2 = bb_swap_1.swap_dimensions()
    bb_swap_3 = bb_swap_2.swap_dimensions()
    bb_swap_4 = bb_swap_3.swap_dimensions()

    assert bb_swap_1.center == (42, 52)
    assert bb_swap_1.size == (10, 50)
    assert bb_swap_1.rotation.degrees == 90
    assert bb_swap_1.is_equivalent(bb0)

    assert bb_swap_2.center == (42, 52)
    assert bb_swap_2.size == (50, 10)
    assert bb_swap_2.rotation.degrees == 0
    assert bb_swap_2.is_equivalent(bb0)

    assert bb_swap_3.center == (42, 52)
    assert bb_swap_3.size == (10, 50)
    assert bb_swap_3.rotation.degrees == 90
    assert bb_swap_3.is_equivalent(bb0)

    assert bb_swap_4.center == (42, 52)
    assert bb_swap_4.size == (50, 10)
    assert bb_swap_4.rotation.degrees == 0
    assert bb_swap_4.is_equivalent(bb0)


def test_normalized():
    bb0 = OBBox2D((42, 52), (50, 10), Angle(degrees=-270))
    bb0n = bb0.normalized()

    assert bb0n.width >= bb0n.height
    assert bb0n.rotation.degrees == -90
    assert bb0n.is_equivalent(bb0)
    assert bb0n.normalized() == bb0n

    bb1 = OBBox2D((42, 52), (10, 50), Angle(degrees=0))
    bb1n = bb1.normalized()

    assert bb1n.width >= bb1n.height
    assert bb1n.rotation.degrees == 90
    assert bb1n.is_equivalent(bb1)
    assert bb1n.normalized() == bb1n

    assert bb1n.is_equivalent(bb0n)


def test_equivalence():
    # Same width height, angle is multiple of 90.
    bb0 = OBBox2D((42, 52), (10, 10), Angle(degrees=0))
    bb90 = OBBox2D((42, 52), (10, 10), Angle(degrees=90))
    bbn90 = OBBox2D((42, 52), (10, 10), Angle(degrees=-90))
    bb180 = OBBox2D((42, 52), (10, 10), Angle(degrees=180))
    bb270 = OBBox2D((42, 52), (10, 10), Angle(degrees=270))
    bb360 = OBBox2D((42, 52), (10, 10), Angle(degrees=360))

    assert bb0.is_equivalent(bb0)
    assert bb0.is_equivalent(bb90)
    assert bb0.is_equivalent(bbn90)
    assert bb0.is_equivalent(bb180)
    assert bb0.is_equivalent(bb270)
    assert bb0.is_equivalent(bb360)
    assert bb90.is_equivalent(bb360)

    # Translated
    bb_translated = OBBox2D((11, 12), (10, 10), Angle(degrees=0))
    assert not bb0.is_equivalent(bb_translated)

    # Rotated 45 degrees
    bb45 = OBBox2D((42, 52), (10, 10), Angle(degrees=45))
    assert not bb0.is_equivalent(bb45)

    # Width/height swapped and rotated 90 degrees
    bbwide0 = OBBox2D((42, 52), (20, 10), Angle(degrees=0))
    bbtall90 = OBBox2D((42, 52), (10, 20), Angle(degrees=90))
    bbtalln90 = OBBox2D((42, 52), (10, 20), Angle(degrees=-90))

    assert bbwide0.is_equivalent(bbtall90)
    assert bbwide0.is_equivalent(bbtalln90)
    assert bbtall90.is_equivalent(bbtalln90)


def test_equality():
    a = OBBox2D((42, 52), (10, 10), Angle(degrees=0))
    b = OBBox2D((42, 52), (10, 10), Angle(degrees=0))
    c = OBBox2D((40, 50), (10, 10), Angle(degrees=0))
    d = OBBox2D((42, 52), (11, 11), Angle(degrees=0))
    e = OBBox2D((42, 52), (10, 10), Angle(degrees=90))

    assert a == b
    assert a != c
    assert a != d
    assert a != e


def test_overlap_area():
    a = OBBox2D((0, 0), (20, 10), Angle(degrees=0))
    b = OBBox2D((0, 0), (20, 10), Angle(degrees=90))

    assert a.intersection_area(b) == 100

    c = OBBox2D((100, 100), (10, 10), Angle(degrees=0))

    assert a.intersection_area(c) == 0
    assert b.intersection_area(c) == 0

    assert c.intersection_area(c) == c.area


def test_intersection_over_union():
    a = OBBox2D((0, 0), (10, 10), Angle(degrees=0))
    b = OBBox2D((5, 5), (10, 10), Angle(degrees=0))
    c = OBBox2D((20, 20), (10, 10), Angle(degrees=0))

    assert a.intersection_over_union(a) == 1
    assert a.intersection_over_union(b) == 1 / 7
    assert b.intersection_over_union(a) == 1 / 7
    assert a.intersection_over_union(c) == 0


def test_repr():
    bb0 = OBBox2D((42, 52), (10, 10), Angle(degrees=0))

    rrepr = rich.pretty.pretty_repr(bb0)
    repr_ = repr(bb0)
    assert rrepr == repr_ == "OBBox2D(center=(42.0, 52.0), size=(10.0, 10.0), rotation=Angle(degrees=0))"


def test_str_format():
    bb0 = OBBox2D((42, 52), (10, 10), Angle(degrees=90))
    assert str(bb0) == "OBBox2D @ (42.0, 52.0) 10.0 x 10.0 90 °"
