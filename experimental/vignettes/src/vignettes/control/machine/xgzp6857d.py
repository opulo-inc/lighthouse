# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Basic driver for the XGZP6857D i2c vacuum sensor

See https://cfsensor.com/wp-content/uploads/2022/11/XGZP6857D-Pressure-Sensor-V2.5.pdf
"""

import enum
import time

from .i2c import I2C

_I2C_ADDR = 0x6D
_REG_DATA_MSB = 0x06
_REG_DATA_CSB = 0x07
_REG_DATA_LSB = 0x08
_REG_TEMP_MSB = 0x09
_REG_TEMP_LSB = 0x0A
_REG_CMD = 0x30
_REG_SYS_CONFIG = 0xA5
_REG_P_CONFIG = 0xA6

_CMD_START_CONVERSION = 0b1000
_CMD_COMBINED_CONVERSION = 0b0010
_CMD_SLEEP_CONVERSION = 0b0011


class PressureRange(enum.IntEnum):
    K_RAW = 1
    K_500_TO_5000_KPA = 8
    K_260_TO_500_KPA = 16
    K_130_TO_260_KPA = 32
    K_65_TO_130_KPA = 64
    K_32_TO_65_KPA = 128
    K_16_TO_32_KPA = 256
    K_8_TO_16_KPA = 512
    K_4_TO_8_KPA = 1024
    K_2_TO_4_KPA = 2048
    K_1_TO_2_KPA = 4096


def read_pressure(*, i2c: I2C, pressure_range_factor=PressureRange.K_RAW):
    # Configure measurement
    i2c.send(
        addr=_I2C_ADDR,
        data=bytes([_REG_CMD, _CMD_START_CONVERSION | _CMD_COMBINED_CONVERSION]),
    )

    # Wait 20ms for the measurement according to datasheet. Alternatively, we
    # could readback the 0x30 register and check for bit 3 to be clear, but by
    # the time Marlin does all that it'll probably have been 20ms anyway, so, 🤷‍♀️
    time.sleep(0.2)

    # Read the 24-bit measurement stored across three registers
    result_bytes = []

    for reg in [_REG_DATA_MSB, _REG_DATA_MSB, _REG_DATA_LSB]:
        byte = i2c.transaction(
            addr=_I2C_ADDR,
            request_data=bytes([reg]),
            response_size=1,
        )
        if byte is None:
            msg = "Could not read byte from i2c response"
            # TODO: Change this error type
            raise RuntimeError(msg)
        result_bytes.append(byte)

    result = result_bytes[0] << 16 | result_bytes[1] << 8 | result_bytes[2]

    if result & 0x800000:
        result = result - 2**24

    return result / pressure_range_factor
