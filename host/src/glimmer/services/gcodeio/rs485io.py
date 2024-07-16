# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Helpers for communicating with RS485 devices via Marlin's G-code implementation.

See:
- https://github.com/MarlinFirmware/Marlin/pull/25680
"""

import abc
from typing import override


class AbstractRS485IO(abc.ABC):
    @abc.abstractmethod
    def transaction(self, *, packet: bytes) -> bytes:
        raise NotImplementedError


class RS485IOStub(AbstractRS485IO):
    """Stub implementation of RS485IO for testing"""

    requests: list[bytes]
    responses: list[str | bytes | Exception]

    def __init__(self):
        super().__init__()
        self.requests = []
        self.responses = []

    @override
    def transaction(self, *, packet: bytes) -> bytes:
        self.requests.append(packet)
        print(packet, self.responses)
        resp = self.responses.pop(0)

        match resp:
            case Exception():
                raise resp
            case str():
                return bytes.fromhex(resp)
            case bytes() | bytearray() | memoryview():
                return resp


class RS485Error(OSError):
    pass


class RS485WriteError(RS485Error):
    reason: str

    def __init__(self, reason):
        self.reason = reason
        msg = f"Write error: {reason}"
        super().__init__(msg)


class RS485ReadError(RS485Error):
    pass


class RS485TimeoutError(RS485ReadError):
    pass


class RS485UnexpectedPacketError(RS485ReadError):
    pass
