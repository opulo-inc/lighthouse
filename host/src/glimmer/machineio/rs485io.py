# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""RS485 I/O"""

from __future__ import annotations

from collections.abc import Buffer
from dataclasses import dataclass, field
from typing import Protocol, override


class IRS485IO(Protocol):
    """RS-485 I/O interface"""

    def transaction(self, *, request: bytes) -> RS485TransactionResult: ...


class RS485Error(IOError):
    request: bytes
    response: str | bytes | None

    def __init__(self, *, request: bytes = b"", response: str | bytes | None = None, msg: str | None = None):
        self.request = request
        self.response = response
        msg = msg or self.__doc__
        msg = f"{msg}\nrequest: 0x{request.hex().upper()}"

        if response is not None:
            msg = f"{msg}\nresponse: {response!r}"

        super().__init__(msg)


class RS485WriteError(RS485Error):
    """Error writing to bus"""

    pass


class RS485ReadError(RS485Error):
    """Error reading from bus"""

    pass


class RS485TimeoutError(RS485ReadError):
    """Timed out when reading from bus"""

    pass


class RS485InvalidPacketError(RS485ReadError):
    """Invalid packet read from bus"""

    pass


class RS485UnexpectedPacketError(RS485ReadError):
    """Unexpected packet read from bus"""

    pass


@dataclass(kw_only=True, slots=True, frozen=True)
class RS485TransactionResult:
    request: bytes
    responses: list[bytes] = field(default_factory=list)
    errors: list[RS485Error] = field(default_factory=list)


class RS485IOStub(IRS485IO):
    """Stub implementation of RS-485 I/O for testing"""

    requests: list[bytes]
    responses: list[str | Buffer | Exception | RS485TransactionResult]

    def __init__(self):
        super().__init__()
        self.requests = []
        self.responses = []

    @override
    def transaction(self, *, request: bytes) -> RS485TransactionResult:
        self.requests.append(request)
        resp = self.responses.pop(0)

        match resp:
            case RS485TransactionResult():
                return resp
            case Exception():
                raise resp
            case bytes() | bytearray() | Buffer():
                return RS485TransactionResult(request=request, responses=[bytes(resp)])
            case str():
                return RS485TransactionResult(request=request, responses=[bytes.fromhex(resp)])
