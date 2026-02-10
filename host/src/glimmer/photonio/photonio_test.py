# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from glimmer.machineio import RS485Error, RS485IOStub, RS485ReadError, RS485TimeoutError

from . import PhotonIO
from .packets import Command, GetFeederUUIDCommand, Response, ResponseStatus
from .photonio import PhotonFeederError, PhotonNoReplyError, PhotonProtocolError


def test_get_uuid():
    rs485 = RS485IOStub()
    photon = PhotonIO(rs485)

    # From real device
    rs485.responses.append("0001000D4A00002680045055530420383037")

    reply = photon.get_uuid(0x01)

    assert reply == "002680045055530420383037"

    # Check that request is a valid packet
    request = Command.decode(rs485.requests[0])
    assert isinstance(request, GetFeederUUIDCommand)
    assert request.from_addr == 0
    assert request.to_addr == 1


def test_get_uuid_no_reply():
    rs485 = RS485IOStub()
    photon = PhotonIO(rs485)

    rs485.responses.append(RS485TimeoutError())

    reply = photon.get_uuid(0x01)

    assert reply is None


def test_errors():
    rs485 = RS485IOStub()
    photon = PhotonIO(rs485)

    rs485.responses.append(RS485TimeoutError())
    with pytest.raises(PhotonNoReplyError):
        _ = photon.send(Command(), Response)

    rs485.responses.append(RS485ReadError())
    with pytest.raises(PhotonProtocolError):
        _ = photon.send(Command(), Response)

    rs485.responses.append(RS485Error())
    with pytest.raises(PhotonProtocolError):
        _ = photon.send(Command(), Response)

    rs485.responses.append("00")
    with pytest.raises(PhotonProtocolError, match="packet header data"):
        _ = photon.send(Command(), Response)

    rs485.responses.append(Response(packet_id=99).pack().hex())
    with pytest.raises(PhotonProtocolError, match="packet_id"):
        _ = photon.send(Command(), Response)

    rs485.responses.append(
        Response(
            packet_id=photon._packet_id,  # pyright: ignore[reportPrivateUsage]
            status=ResponseStatus.UNKNOWN,
        )
        .pack()
        .hex()
    )
    with pytest.raises(PhotonFeederError):
        _ = photon.send(Command(), Response)
