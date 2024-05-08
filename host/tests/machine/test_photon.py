# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.machine.photon import Photon
from glimmer.machine.photon.packets import Command, GetFeederUUIDCommand
from glimmer.machine.rs485 import RS485TimeoutError

from .utils import RS485Stub


def test_photon_get_uuid():
    rs485 = RS485Stub()
    photon = Photon(rs485)

    # From real device
    rs485.responses.append("0001000D4A00002680045055530420383037")

    reply = photon.get_uuid(0x01)

    assert reply == "002680045055530420383037"

    # Check that request is a valid packet
    request = Command.decode(rs485.requests[0])
    assert isinstance(request, GetFeederUUIDCommand)
    assert request.from_addr == 0
    assert request.to_addr == 1


def test_photon_get_uuid_no_reply():
    rs485 = RS485Stub()
    photon = Photon(rs485)

    rs485.responses.append(RS485TimeoutError())

    reply = photon.get_uuid(0x01)

    assert reply is None
