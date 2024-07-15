# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from typing import override

from .rs485 import AbstractRS485


class RS485Stub(AbstractRS485):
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
