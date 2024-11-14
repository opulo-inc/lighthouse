# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Helpers for communicating with RS485 devices via Marlin's G-code implementation.

See:
- https://github.com/MarlinFirmware/Marlin/pull/25680
"""

from typing import override

from glimmer.common import logging
from glimmer.subsystems.machineio.types.gcodeio import IGCodeIO
from glimmer.subsystems.machineio.types.rs485io import (
    IRS485IO,
    RS485Error,
    RS485ReadError,
    RS485TimeoutError,
    RS485UnexpectedPacketError,
    RS485WriteError,
)


class MarlinRS485IO(IRS485IO):
    def __init__(self, io: IGCodeIO):
        super().__init__()
        self.io = io
        self._log = logging.bind(prefix="rs485")

    @override
    def transaction(self, *, packet: bytes) -> bytes:
        request = f"M485 {packet.hex().upper()}"
        response = self.io.send(request).result()

        # Process line by line, since the reply can contain multiple lines
        for line in response.splitlines():
            return _decode_response(line)

        msg = "No reply"
        raise RS485ReadError(msg)


def _decode_response(line: str) -> bytes:
    prefix, rest = line.split(":", 1)
    rest = rest.strip()

    match prefix:
        # See: https://github.com/Jnesselr/Marlin/blob/f1afaa134962afb135423af1e875036f6616b7cb/Marlin/src/gcode/feature/rs485/M485.cpp#L104
        # Response looks like: "rs485-reply: 0001000DE3000026800B5055530420383037"
        case "rs485-reply":
            # See: https://github.com/Jnesselr/Marlin/blob/f1afaa134962afb135423af1e875036f6616b7cb/Marlin/src/gcode/feature/rs485/M485.cpp#L102
            if rest == "TIMEOUT":
                raise RS485TimeoutError

            try:
                return bytes.fromhex(rest)
            except ValueError as err:
                msg = f"Invalid packet data {rest}"
                raise RS485ReadError(msg) from err

        # See: https://github.com/Jnesselr/Marlin/blob/jnesselr/M485/Marlin/src/gcode/feature/rs485/M485.cpp#L86
        case "rs485-unexpected-packet":
            msg = f"Unexpected packet {rest}"
            raise RS485UnexpectedPacketError(msg)

        case "Error":
            # See: https://github.com/Jnesselr/Marlin/blob/f1afaa134962afb135423af1e875036f6616b7cb/Marlin/src/gcode/feature/rs485/M485.cpp#L42
            raise RS485WriteError(rest)

        case _:
            msg = f"Unknown reply {line}"
            raise RS485Error(msg)
