# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from typing import override

from glimmer.machine.i2c import AbstractI2C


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
