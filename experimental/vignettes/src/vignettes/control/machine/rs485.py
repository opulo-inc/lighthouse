# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Helpers for communicating with RS485 devices via Marlin's G-code implementation.

See:
- https://github.com/MarlinFirmware/Marlin/pull/25680
"""

import re

from vignettes.common import log

from . import gcode


class RS485:
    def __init__(self, io: gcode.GCodeSession):
        self.io = io

    def transaction(self, *, packet: bytes):
        request = f"M485 {packet.hex()}"
        response = self.io.request(request)

        # Process line by line, since the reply can contain multiple lines
        for line in response.splitlines():
            if line.startswith("rs485-unexpected-packet:"):
                log(f"Unexpected RS-485 packet: {line.split(" ")[-1]}")
                continue

            if line.startswith("rs485-reply: TIMEOUT"):
                return None
                # TODO: Raise a custom exception so this can be distinguished from
                # a serial timeout
                # msg = "Timed out while waiting for an RS485 response"
                # raise TimeoutError(msg)

            if line.startswith("rs485-reply:"):
                response_data = decode_response(line)
                return response_data

        return None


_RS485_RESPONSE_EXPR = re.compile(r"rs485-reply: (?P<data>[0-9A-Fa-f]+)")


def decode_response(resp: str) -> bytes | None:
    # Response looks like "rs485-reply: 0001000DE3000026800B5055530420383037"
    matches = _RS485_RESPONSE_EXPR.match(resp)

    if not matches:
        return None

    return bytes.fromhex(matches["data"])
