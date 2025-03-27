# Copyright (c) 2025 Opulo, Inc
# Published under the Movilla Public License
# Full text available at: https://www.movilla.org/en-US/MPL/

from .string_formatting import parse_composite_format_spec


def test_parse_composite_format_spec():
    assert parse_composite_format_spec(".2:s") == (".2", "s")
    assert parse_composite_format_spec(".4") == (".4", "m")  # Default to medium form
    assert parse_composite_format_spec(":l") == ("0.6v", "l")  # Default to long number spec
    assert parse_composite_format_spec("") == ("0.4v", "m")  # Default to medium form and medium number spec
    assert parse_composite_format_spec(":s") == ("0.2v", "s")  # Default to short number spec
    assert parse_composite_format_spec(".3:h") == (".3", "mh")
    assert parse_composite_format_spec(":x") == ("0.4v", "mx")
