# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from .gcodeio import GCodeIOStub
from .marlin_rs485io import MarlinRS485IO
from .rs485io import (
    RS485ReadError,
    RS485TimeoutError,
    RS485UnexpectedPacketError,
    RS485WriteError,
)

type SessionAndRS485 = tuple[GCodeIOStub, MarlinRS485IO]


@pytest.fixture
def session_and_rs485() -> SessionAndRS485:
    session = GCodeIOStub()
    rs485 = MarlinRS485IO(session)
    return session, rs485


def test_rs485(session_and_rs485: SessionAndRS485):
    session, rs485 = session_and_rs485

    session.responses.append("rs485-reply: 01020304")

    reply = rs485.transaction(request=bytes([0x0, 0xFF, 0x0, 0xFF]))
    assert reply.responses == [bytes([0x1, 0x2, 0x3, 0x4])]

    assert session.requests[0] == "M485 00FF00FF"


def test_rs485_empty_reply(session_and_rs485: SessionAndRS485):
    session, rs485 = session_and_rs485

    session.responses.append("")

    with pytest.raises(RS485ReadError, match="No reply"):
        _ = rs485.transaction(request=bytes([0x0, 0xFF, 0x0, 0xFF]))


def test_rs485_invalid_reply(session_and_rs485: SessionAndRS485):
    session, rs485 = session_and_rs485

    session.responses.append("rs485-reply: lolwhat")

    with pytest.raises(RS485ReadError):
        _ = rs485.transaction(request=bytes([0x0, 0xFF, 0x0, 0xFF]))


def test_rs485_timeout(session_and_rs485: SessionAndRS485):
    session, rs485 = session_and_rs485

    session.responses.append("rs485-reply: TIMEOUT")

    with pytest.raises(RS485TimeoutError):
        _ = rs485.transaction(request=bytes([0x0, 0xFF, 0x0, 0xFF]))


def test_rs485_unexpected_packet(session_and_rs485: SessionAndRS485):
    session, rs485 = session_and_rs485

    session.responses.append("rs485-unexpected-packet: 01020304")

    with pytest.raises(RS485UnexpectedPacketError):
        _ = rs485.transaction(request=bytes([0x0, 0xFF, 0x0, 0xFF]))


def test_rs485_write_error(session_and_rs485: SessionAndRS485):
    session, rs485 = session_and_rs485

    session.responses.append("Error:RS485: Write failed interrupted")

    with pytest.raises(RS485WriteError, match="interrupted"):
        _ = rs485.transaction(request=bytes([0x0, 0xFF, 0x0, 0xFF]))


def test_rs485_invalid_request(session_and_rs485: SessionAndRS485):
    session, rs485 = session_and_rs485

    session.responses.append("Error:String must contain an even number of bytes.")

    with pytest.raises(RS485WriteError, match="even number"):
        _ = rs485.transaction(request=bytes([0x0, 0xFF, 0x0, 0xFF]))
