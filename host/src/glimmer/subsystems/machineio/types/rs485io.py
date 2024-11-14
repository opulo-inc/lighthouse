# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""RS485 I/O"""

from collections.abc import ByteString
from typing import Protocol, override


class IRS485IO(Protocol):
    """RS-485 I/O interface"""

    def transaction(self, *, packet: bytes) -> bytes: ...


class RS485Error(IOError):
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


class RS485IOStub(IRS485IO):
    """Stub implementation of RS-485 I/O for testing"""

    requests: list[ByteString]
    responses: list[str | ByteString | Exception]

    def __init__(self):
        super().__init__()
        self.requests = []
        self.responses = []

    @override
    def transaction(self, *, packet: ByteString) -> bytes:
        self.requests.append(packet)
        resp = self.responses.pop(0)

        match resp:
            case Exception():
                raise resp
            case str():
                return bytes.fromhex(resp)
            case memoryview() | bytes() | bytearray():
                return bytes(resp)
