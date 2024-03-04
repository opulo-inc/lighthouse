# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pytest

from glimmer.common import format_units


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (60 * 60 * 24, "1d"),
        (60 * 60 * 6, "6h"),
        (60 * 60, "1h"),
        (60 * 59, "59m"),
        (60 * 10, "10m"),
        (60, "1m"),
        (1, "1s"),
        (0.1, "100ms"),
        (0.01, "10ms"),
        (0.001, "1ms"),
        (0.0001, "100μs"),
        (0.00001, "10μs"),
        (0.000001, "1μs"),
        (0.0000001, "100ns"),
        (0.00000001, "10ns"),
        (0.000000001, "1ns"),
    ],
)
def test_format_seconds(value, expected):
    assert f"{format_units.seconds(value)}" == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (100000000000, "100Gm"),
        (10000000000, "10Gm"),
        (1000000000, "1Gm"),
        (100000000, "100Mm"),
        (10000000, "10Mm"),
        (1000000, "1Mm"),
        (100000, "100km"),
        (10000, "10km"),
        (1000, "1km"),
        (100, "100m"),
        (10, "10m"),
        (1, "1m"),
        (0.1, "100mm"),
        (0.01, "10mm"),
        (0.001, "1mm"),
        (0.0001, "100μm"),
        (0.00001, "10μm"),
        (0.000001, "1μm"),
        (0.0000001, "100nm"),
        (0.00000001, "10nm"),
        (0.000000001, "1nm"),
    ],
)
def test_format_meters(value, expected):
    assert f"{format_units.meters(value)}" == expected


def test_format_spec():
    q = format_units.seconds(0.1002)
    assert f"{q}" == "100ms"
    assert f"{q:.2}" == "100.20ms"
    assert f"{q: }" == "100 ms"
    assert f"{q:l}" == "100 milliseconds"
    assert f"{q:.2l}" == "100.20 milliseconds"
