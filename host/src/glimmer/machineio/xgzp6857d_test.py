# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pytest

from .i2cio import I2CIOStub
from .xgzp6857d import XGZP6857D, PressureRange


def test_read_pressure(time_stub):
    i2c = I2CIOStub()
    sensor = XGZP6857D(i2c)

    i2c.responses.extend(
        [
            # 3 bytes for the 24-bit pressure reading
            bytes([0x12]),
            bytes([0x34]),
            bytes([0x56]),
        ]
    )

    resp = sensor.read_pressure()
    assert resp == 0x123456

    # 1 request for setting up the measurement, 3 for reading it back.
    assert len(i2c.requests) == 4
    # Measurement config
    assert i2c.requests[0] == (
        0x6D,
        bytes(
            [
                0x30,  # command register,
                0b1010,  # start combined measurement
            ]
        ),
    )
    # Readback bytes
    assert i2c.requests[1] == (0x6D, bytes([0x06]))
    assert i2c.requests[2] == (0x6D, bytes([0x07]))
    assert i2c.requests[3] == (0x6D, bytes([0x08]))


def test_read_pressure_negative(time_stub):
    i2c = I2CIOStub()
    sensor = XGZP6857D(i2c)

    i2c.responses.extend(
        [
            bytes([0b1000_0000]),
            bytes([0x00]),
            bytes([0x42]),
        ]
    )

    resp = sensor.read_pressure()
    assert resp == -8388542


def test_read_converted(time_stub):
    i2c = I2CIOStub()
    sensor = XGZP6857D(i2c, PressureRange.K_1_TO_2_KPA)

    # High value should be approximately 2,048 Pa
    i2c.responses.extend(
        [
            bytes([0x7F]),
            bytes([0xFF]),
            bytes([0xFF]),
        ]
    )
    resp = sensor.read_pressure()
    assert resp == pytest.approx(2048)

    # Low value should be approximately 1,024 Pa
    i2c.responses.extend(
        [
            bytes([0x3F]),
            bytes([0xFF]),
            bytes([0xFF]),
        ]
    )
    resp = sensor.read_pressure()
    assert resp == pytest.approx(1024)
