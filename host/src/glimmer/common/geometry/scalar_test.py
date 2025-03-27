# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from .scalar import format_scalar, parse_scalar_format_spec


def test_parse_scalar_format_spec_passthrough():
    assert parse_scalar_format_spec("") == ""
    assert parse_scalar_format_spec(".2f") == ".2f"
    assert parse_scalar_format_spec(".2g") == ".2g"


def test_parse_scalar_format_spec():
    opts = parse_scalar_format_spec("z")
    assert not isinstance(opts, str)
    assert opts.precision == 6  # default
    assert opts.width == -1

    opts = parse_scalar_format_spec(".2z")
    assert not isinstance(opts, str)
    assert opts.precision == 2

    opts = parse_scalar_format_spec("+.2z")
    assert not isinstance(opts, str)
    assert opts.precision == 2
    assert opts.sign == "+"

    opts1 = parse_scalar_format_spec("+0.2z")
    assert opts1 == opts

    opts = parse_scalar_format_spec("+.2+z")
    assert not isinstance(opts, str)
    assert opts.precision == 2
    assert opts.trim == "+"

    opts = parse_scalar_format_spec("+5.2+z")
    assert not isinstance(opts, str)
    assert opts.precision == 2
    assert opts.trim == "+"
    assert opts.width == 5

    opts1 = parse_scalar_format_spec("+05.2+z")
    assert opts1 == opts


def test_format_scalar():
    assert format_scalar(42, "z") == "42"
    assert format_scalar(42.123123456, "z") == "42.123123"
    assert format_scalar(42.00001, ".3z") == "42"
    assert format_scalar(42.00001, ".3-z") == "42"
    assert format_scalar(42.00001, ".3+z") == "42.000"
    assert format_scalar(42.00001, ".3_z") == "42.0"
    assert format_scalar(42.00001, "+.3_z") == "+42.0"
    assert format_scalar(42.00001, " .3_z") == " 42.0"
    assert format_scalar(42.00001, "10.3_z") == "      42.0"
    assert format_scalar(42.00001, ">10.3_z") == "      42.0"
    assert format_scalar(42.00001, ".>10.3_z") == "......42.0"
    assert format_scalar(42.00001, "<10.3_z") == "42.0      "
    assert format_scalar(42.00001, "^10.3_z") == "   42.0   "
    assert format_scalar(1_000_000.0126, ".3_z") == "1000000.013"
