# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common.geometry import Vec2

from . import gcode


def test_encode():
    assert gcode.encode(g=0, x=200, y=300.4) == "G0 X200 Y300.400000"
    assert gcode.encode(g=1, x=200, y=300.4) == "G1 X200 Y300.400000"
    assert gcode.encode(g=0, x=200, y=None) == "G0 X200"
    assert gcode.encode(g=0, x=None, y=None) == "G0"
    assert gcode.encode(g=0, x=True, y=False) == "G0 X1 Y0"
    assert gcode.encode(g=0, x=False, y=True) == "G0 X0 Y1"


def test_encode_extended():
    assert gcode.encode_extended("SET_PRESSURE_ADVANCE") == "SET_PRESSURE_ADVANCE"
    assert (
        gcode.encode_extended(
            "SET_PRESSURE_ADVANCE",
            extruder="extruder",
            advance=0.001,
            enable=True,
            name="a string with spaces",
            vec=Vec2(1, 2),
        )
        == "SET_PRESSURE_ADVANCE extruder=extruder advance=0.001000 enable=1 name='a string with spaces' vec=1.000000,2.000000"
    )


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
    assert r.float("Z") == 28.342
    assert r.comment == "Comment"

    r = gcode.parse(";Comment")
    assert r is not None
    assert r.comment == "Comment"


def test_parser_message_commands():
    r = gcode.parse("M117 Hello, world!")
    assert r is not None
    assert r.cmd == "M117"
    assert r.message == "Hello, world!"

    r = gcode.parse('M117 "Hello, world!" ; Comment')
    assert r is not None
    assert r.cmd == "M117"
    assert r.message == "Hello, world!"


def test_parser_extended_commands():
    r = gcode.parse(
        "SET_PRESSURE_ADVANCE EXTRUDER=extruder ADVANCE=.001 ENABLE NAME='a string with spaces' OTHER=\"A string with double quotes\" VEC2=1,2"
    )
    assert r is not None
    assert r.cmd == "SET_PRESSURE_ADVANCE"
    assert r.string("extruder") == "extruder"
    assert r.float("advance") == 0.001
    assert r.bool("enable") is True
    assert r.string("name") == "a string with spaces"
    assert r.string("other") == "A string with double quotes"
    assert r.string("vec2") == "1,2"
    assert r.vec2("vec2") == Vec2(1, 2)


def test_parse_position_report():
    r = gcode.parse_position_report("X:0.00 Y:127.00 Z:-145.00 E:0.00 Count X:0 Y:10160 Z:116000")
    assert r["x"] == 0
    assert r["y"] == 127
    assert r["z"] == -145
    assert r["e"] == 0

    r = gcode.parse_position_report(
        "echo:busy\n\nok\nX:0.00 Y:127.00 Z:-145.00 E:0.00 Count X:0 Y:10160 Z:116000\nmeep\n"
    )
    assert r["x"] == 0
    assert r["y"] == 127
    assert r["z"] == -145
    assert r["e"] == 0
