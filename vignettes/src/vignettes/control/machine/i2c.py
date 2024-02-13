# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Helpers for communicating with i2c devices via Marlin's GCODE implementation.

See:
- https://marlinfw.org/docs/gcode/M260.html
- https://marlinfw.org/docs/gcode/M261.html
"""

import enum
import re

from . import gcode


class I2C:
    def __init__(self, io: gcode.GCodeSession):
        self.io = io

    def send(self, *, addr: int, data: bytes):
        for cmd in encode_send(addr, data):
            self.io.request(cmd)

    def receive(self, *, addr: int, count: int):
        resp = self.io.request(encode_receive(addr=addr, count=count, style=I2COutputStyle.HEX))
        return decode_response(resp, style=I2COutputStyle.HEX)

    def transaction(self, *, addr: int, request_data: bytes, response_size: int):
        self.send(addr=addr, data=request_data)
        return self.receive(addr=addr, count=response_size)


def encode_send(addr: int, data: bytes):
    """Encodes an I2C command into a sequence of gcode commands."""
    yield _encode_one(addr=addr)

    for byte in data:
        yield _encode_one(byte=byte)

    yield _encode_one(send=True)


def _encode_one(
    addr: int | None = None,
    byte: int | None = None,
    rewind: bool | None = None,
    send: bool | None = None,
) -> str:
    return gcode.encode(m=260, a=addr, b=byte, r=rewind, s=send)


class I2COutputStyle(enum.IntEnum):
    # See: https://github.com/MarlinFirmware/Marlin/blob/9e879a5b1f801e7572e7948be38a6dad16ad35d8/Marlin/src/feature/twibus.cpp#L100
    # Raw response looks like "echo:i2c-reply from:12 bytes:3 data:abc"
    # This is almost never what you want.
    RAW = 0
    # Hex response looks like "echo:i2c-reply from:12 bytes:3 data:010203"
    HEX = 1
    # Marlin calls this "Decimal", more accurately it's a signed 16-bit int.
    # This response looks like "echo:i2c-reply from:12 bytes:2 data:-23"
    INT16 = 2
    # Marlin calls this Bytes (decimal), but more accurately it's an unsigned
    # 8-bit int, formatted as decimal.
    # This response looks like "echo:i2c-reply from:12 bytes:3 data:1 2 3"
    UINT8 = 3


def encode_receive(*, addr: int, count: int, style: I2COutputStyle | None = I2COutputStyle.HEX):
    return gcode.encode(m=261, a=addr, b=count, s=int(style) if style else None)


_I2C_RESPONSE_EXPR = re.compile(r"echo:i2c-reply: from:(?P<addr>\d+) bytes:(?P<bytes>\d+) data:(?P<data>[0-9A-Fa-f]+)")


def decode_response(resp: str, *, style: I2COutputStyle) -> int | None:
    if style != I2COutputStyle.HEX:
        msg = "Decoding only supported for HEX_BYTES right now"
        raise NotImplementedError(msg)

    matches = _I2C_RESPONSE_EXPR.match(resp)

    if not matches:
        return None

    return int(matches["data"], base=16)
