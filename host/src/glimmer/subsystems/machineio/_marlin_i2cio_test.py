# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.subsystems.machineio import GCodeIOStub

from ._marlin_i2cio import MarlinI2CIO


def test_i2c():
    session = GCodeIOStub()
    i2c = MarlinI2CIO(session)

    # Five empty responses: one for the address, three for the data bytes, one for the send
    session.responses.extend(["", "", "", "", ""])
    # Then one real response for the read
    session.responses.append("echo:i2c-reply: from:12 bytes:3 data:01 FF 20")

    reply = i2c.transaction(addr=1, request_data=bytes([1, 255, 32]), response_size=3)
    assert reply == bytes([1, 255, 32])
