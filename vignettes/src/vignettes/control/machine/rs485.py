# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Helpers for communicating with RS485 devices via Marlin's GCODE implementation.

See:
- https://github.com/MarlinFirmware/Marlin/pull/25680
"""

import re

from . import gcode


class RS485:
    def __init__(self, io: gcode.GCodeSession):
        self.io = io

    def transaction(self, *, packet: bytes):
        request = f"M485 {packet.hex()}"
        response = self.io.request(request)

        # Check for errors
        if response.startswith("rs485-reply: TIMEOUT"):
            return None
            # TODO: Raise a custom exception so this can be distinguished from
            # a serial timeout
            # msg = "Timed out while waiting for an RS485 response"
            # raise TimeoutError(msg)

        # Response looks like "rs485-reply: 0001000DE3000026800B5055530420383037"
        response_data = decode_response(response)
        return response_data


_RS485_RESPONSE_EXPR = re.compile(r"rs485-reply: (?P<data>[0-9A-Fa-f]+)")


def decode_response(resp: str) -> bytes | None:
    matches = _RS485_RESPONSE_EXPR.match(resp)

    if not matches:
        return None

    return bytes.fromhex(matches["data"])
