# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Helpers for communicating with i2c devices via Marlin's G-code implementation.

See:
- https://marlinfw.org/docs/gcode/M260.html
- https://marlinfw.org/docs/gcode/M261.html
"""

import abc
import re
from typing import override

from glimmer.services.gcodeio import gcode
from glimmer.services.gcodeio.gcodeio import AbstractGCodeIO


class AbstractI2C(abc.ABC):
    @abc.abstractmethod
    def send(self, *, addr: int, data: bytes):
        raise NotImplementedError

    @abc.abstractmethod
    def receive(self, *, addr: int, count: int) -> bytes:
        raise NotImplementedError

    def transaction(self, *, addr: int, request_data: bytes, response_size: int) -> bytes:
        self.send(addr=addr, data=request_data)
        return self.receive(addr=addr, count=response_size)


class I2C(AbstractI2C):
    def __init__(self, io: AbstractGCodeIO):
        super().__init__()
        self.io = io

    @override
    def send(self, *, addr: int, data: bytes):
        for cmd in _encode_send(addr, data):
            _ = self.io.send(cmd)

    @override
    def receive(self, *, addr: int, count: int) -> bytes:
        # s=1 means hex style output.
        cmd = gcode.encode(m=261, a=addr, b=count, s=1)
        resp = self.io.send(cmd).result()
        return _decode_response(resp)


class I2CError(OSError):
    pass


def _encode_send(addr: int, data: bytes):
    """Encodes an I2C command into a sequence of gcode commands."""
    yield gcode.encode(m=260, a=addr)

    for byte in data:
        yield gcode.encode(m=260, a=addr, b=byte)

    yield gcode.encode(m=260, s=True)


# See: https://github.com/MarlinFirmware/Marlin/blob/9e879a5b1f801e7572e7948be38a6dad16ad35d8/Marlin/src/feature/twibus.cpp#L100
# Hex response looks like "echo:i2c-reply: from:12 bytes:3 data:01 02 03"
_I2C_RESP_COMMON_EXPR = r"echo:i2c-reply: from:(?P<addr>\d+) bytes:(?P<bytes>\d+)"
_I2C_HEX_RESPONSE_EXPR = re.compile(_I2C_RESP_COMMON_EXPR + r" data:(?P<data>([0-9A-Fa-f]\s?)+)")


def _decode_response(resp: str) -> bytes:
    matches = _I2C_HEX_RESPONSE_EXPR.match(resp)

    if not matches:
        msg = f"Could not decode i2c response: {resp}"
        raise I2CError(msg)

    data = matches["data"]
    data_split = data.split(" ")
    data_parsed = [int(x, 16) for x in data_split]

    return bytes(data_parsed)
