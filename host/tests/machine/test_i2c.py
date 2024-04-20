# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import override

from glimmer.base.threading.promise import Promise
from glimmer.machine.gcode_session import AbstractGCodeSession
from glimmer.machine.i2c import I2C


class SessionStub(AbstractGCodeSession):
    requests: list[str]
    responses: list[str]

    def __init__(self):
        super().__init__()
        self.requests = []
        self.responses = []

    @override
    def send(self, cmd: str) -> Promise[str]:
        self.requests.append(cmd)
        print(self.requests)
        p = Promise[str]()
        p.resolve(self.responses.pop(0))
        return p


def test_i2c():
    session = SessionStub()
    i2c = I2C(session)

    # Five empty responses: one for the address, three for the data bytes, one for the send
    session.responses.extend(["", "", "", "", ""])
    # Then one real response for the read
    session.responses.append("echo:i2c-reply: from:12 bytes:3 data:01 FF 20")

    reply = i2c.transaction(addr=1, request_data=bytes([1, 255, 32]), response_size=3)
    assert reply == bytes([1, 255, 32])
