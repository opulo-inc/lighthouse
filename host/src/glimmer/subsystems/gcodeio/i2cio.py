# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""I2C I/O"""

import abc
from typing import override


class AbstractI2CIO(abc.ABC):
    @abc.abstractmethod
    def send(self, *, addr: int, data: bytes):
        raise NotImplementedError

    @abc.abstractmethod
    def receive(self, *, addr: int, count: int) -> bytes:
        raise NotImplementedError

    def transaction(self, *, addr: int, request_data: bytes, response_size: int) -> bytes:
        self.send(addr=addr, data=request_data)
        return self.receive(addr=addr, count=response_size)


class I2CError(IOError):
    pass


class I2CIOStub(AbstractI2CIO):
    """I2C I/O stub for testing"""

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
