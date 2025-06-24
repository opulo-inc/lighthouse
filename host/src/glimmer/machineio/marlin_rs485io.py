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

from .gcodeio import IGCodeIO
from .rs485io import (
    IRS485IO,
    RS485Error,
    RS485InvalidPacketError,
    RS485ReadError,
    RS485TimeoutError,
    RS485TransactionResult,
    RS485UnexpectedPacketError,
    RS485WriteError,
)


class MarlinRS485IO(IRS485IO):
    def __init__(self, io: IGCodeIO):
        super().__init__()
        self.io = io
        self._log = logging.bind(prefix="rs485")

    @override
    def transaction(self, *, request: bytes) -> RS485TransactionResult:
        gcode_request = f"M485 {request.hex().upper()}"
        raw_response = self.io.send(gcode_request).result()
        responses = []
        errors = []

        # Process line by line, since the reply can contain multiple lines
        for line in raw_response.splitlines():
            try:
                responses.append(_decode_response(request, line))
            except RS485Error as err:
                errors.append(err)

        if responses:
            return RS485TransactionResult(
                request=request,
                responses=responses,
                errors=errors,
            )

        # In most cases, there will only be one error in the stream.
        if len(errors) == 1:
            raise errors[0]

        # But it is possible for multiple ones to show up, in that case, we just raise a generic read error.
        if errors:
            msg = "Multiple errors from bus with no valid response"
            raise RS485ReadError(request=request, response=raw_response, msg=msg)

        msg = "No reply from bus"
        raise RS485ReadError(request=request, response=raw_response, msg=msg)


def _decode_response(request: bytes, line: str) -> bytes:
    prefix, rest = line.split(":", 1)
    rest = rest.strip()

    match prefix:
        # See: https://github.com/Jnesselr/Marlin/blob/f1afaa134962afb135423af1e875036f6616b7cb/Marlin/src/gcode/feature/rs485/M485.cpp#L104
        # Response looks like: "rs485-reply: 0001000DE3000026800B5055530420383037"
        case "rs485-reply":
            # See: https://github.com/Jnesselr/Marlin/blob/f1afaa134962afb135423af1e875036f6616b7cb/Marlin/src/gcode/feature/rs485/M485.cpp#L102
            if rest == "TIMEOUT":
                raise RS485TimeoutError(request=request, response=line)

            try:
                return bytes.fromhex(rest)
            except ValueError as err:
                raise RS485InvalidPacketError(request=request, response=line) from err

        # See: https://github.com/Jnesselr/Marlin/blob/jnesselr/M485/Marlin/src/gcode/feature/rs485/M485.cpp#L86
        case "rs485-unexpected-packet":
            raise RS485UnexpectedPacketError(request=request, response=line)

        case "Error":
            # See: https://github.com/Jnesselr/Marlin/blob/f1afaa134962afb135423af1e875036f6616b7cb/Marlin/src/gcode/feature/rs485/M485.cpp#L42
            raise RS485WriteError(request=request, response=line)

        case _:
            msg = "Unknown reply from Marlin"
            raise RS485Error(request=request, response=line, msg=msg)
