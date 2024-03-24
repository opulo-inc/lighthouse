# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from decimal import Decimal

from glimmer.machine import gcode


def test_parser():
    r = gcode.parse("G28")
    assert r is not None
    assert r.cmd == "G28"

    r = gcode.parse("G28 X Y")
    assert r is not None
    assert r.cmd == "G28"
    assert "X" in r
    assert "Y" in r
    assert "Z" not in r

    r = gcode.parse("G0 X30 Y-31 Z+28.342 ;Comment")
    assert r is not None
    assert r.cmd == "G0"
    assert r.int("X") == 30
    assert r.float("Y") == -31
    assert r.decimal("Z") == Decimal("28.342")
    assert r.comment == "Comment"

    r = gcode.parse("M117 Hello, world!")
    assert r is not None
    assert r.cmd == "M117"
    assert r.message == "Hello, world!"

    r = gcode.parse("SET_PRESSURE_ADVANCE EXTRUDER=extruder ADVANCE=.001")
    assert r is not None
    assert r.cmd == "SET_PRESSURE_ADVANCE"
    assert r.string("EXTRUDER") == "extruder"
    assert r.decimal("ADVANCE") == Decimal("0.001")

    r = gcode.parse(";Comment")
    assert r is not None
    assert r.comment == "Comment"
