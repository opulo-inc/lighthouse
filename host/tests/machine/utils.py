# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from typing import override

from glimmer.common.threading.promise import Promise
from glimmer.services.gcodeio.gcodeio import AbstractGCodeIO
from glimmer.services.machine._drivers.i2c import AbstractI2C
from glimmer.services.photon.protocol.rs485 import AbstractRS485


class GCodeIOStub(AbstractGCodeIO):
    requests: list[str]
    responses: list[str]

    def __init__(self):
        super().__init__()
        self.requests = []
        self.responses = []

    @override
    def send(self, cmd: str) -> Promise[str]:
        self.requests.append(cmd)
        p = Promise[str]()
        p.resolve(self.responses.pop(0))
        return p


class I2CStub(AbstractI2C):
    requests: list[tuple[int, bytes]]
    responses: list[bytes]

    def __init__(self):
        super().__init__()
        self.requests = []
        self.responses = []

    @override
    def send(self, *, addr: int, data: bytes):
        self.requests.append((addr, data))

    @override
    def receive(self, *, addr: int, count: int) -> bytes:
        return self.responses.pop(0)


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
