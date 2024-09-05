# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Low-level Photon protocol packets.

References:
- https://github.com/photonfirmware/photon/blob/08e6dde0df4faec6911b31d620de31bf39a99e0d/photon/src/PhotonFeederProtocol.h
"""

import dataclasses
import enum
from collections.abc import ByteString
from typing import override

from glimmer.common.struct import Packet, Struct

from .crc8 import crc8

HOST_ADDR = 0
BROADCAST_ADDR = 0xFF


@dataclasses.dataclass
class Header(Packet):
    FORMAT = Struct(">BBBBB")

    to_addr: int = 0
    from_addr: int = 0
    packet_id: int = 0
    payload_len: int = 0
    crc: int = 0

    def calculate_crc(self):
        # Photon *leaves the crc* byte out of the calculation instead of
        # just calculating it with a value of zero. Yes, this affects the final
        # crc.
        without_crc = super().pack()
        crc_bytes = without_crc[:4] + without_crc[5:]
        return crc8(crc_bytes)

    def calculate_payload_len(self):
        return self.FORMAT.size - Header.FORMAT.size

    @override
    def pack(self) -> bytes:
        self.payload_len = self.calculate_payload_len()
        self.crc = self.calculate_crc()
        return super().pack()

    @override
    @classmethod
    def unpack(cls, data: bytes, *, validate_crc: bool = True, strict_len: bool = False):
        inst = super().unpack(data, strict_len=strict_len)

        if validate_crc:
            expected_crc = inst.calculate_crc()
            if inst.crc != expected_crc:
                msg = f"Expected crc {expected_crc:02x}, found {inst.crc:02x}"
                raise ValueError(msg)

        return inst


@dataclasses.dataclass
class Command(Header):
    FORMAT = Struct(Header.FORMAT.format + "B")
    COMMAND_ID = 0x00
    command_id: int = 0

    def __post_init__(self):
        if not self.command_id:
            self.command_id = self.COMMAND_ID

    @classmethod
    def decode(cls, data: ByteString):
        data = bytes(data)
        command = Command.unpack(data, validate_crc=False)

        for cmdcls in [
            GetFeederUUIDCommand,
            InitializeFeederCommand,
            GetProtocolVersionCommand,
            MoveFowardCommand,
            MoveBackwardCommand,
            MoveStatusCommand,
            VendorOptionsCommand,
            GetFeederAddressCommand,
            IdentifyFeederCommand,
            ProgramFeederFloorAddressCommand,
            FindUninitializedFeedersCommand,
        ]:
            if command.command_id == cmdcls.COMMAND_ID:
                return cmdcls.unpack(data)

        return command


@dataclasses.dataclass
class GetFeederUUIDCommand(Command):
    COMMAND_ID = 0x01


@dataclasses.dataclass
class InitializeFeederCommand(Command):
    FORMAT = Struct(Command.FORMAT.format + "12s")
    COMMAND_ID = 0x02
    uuid: bytes = b"\0" * 12


@dataclasses.dataclass
class GetProtocolVersionCommand(Command):
    COMMAND_ID = 0x03


@dataclasses.dataclass
class MoveFowardCommand(Command):
    FORMAT = Struct(Command.FORMAT.format + "B")
    COMMAND_ID = 0x04
    distance: int = 0


@dataclasses.dataclass
class MoveBackwardCommand(Command):
    FORMAT = Struct(Command.FORMAT.format + "B")
    COMMAND_ID = 0x05
    distance: int = 0


@dataclasses.dataclass
class MoveStatusCommand(Command):
    COMMAND_ID = 0x06


@dataclasses.dataclass
class VendorOptionsCommand(Command):
    FORMAT = Struct(Command.FORMAT.format + "20s")
    COMMAND_ID = 0xBF
    options: bytes = b"\0" * 20


@dataclasses.dataclass
class GetFeederAddressCommand(Command):
    FORMAT = Struct(Command.FORMAT.format + "12s")
    COMMAND_ID = 0xC0
    uuid: bytes = b"\0" * 12


@dataclasses.dataclass
class IdentifyFeederCommand(Command):
    FORMAT = Struct(Command.FORMAT.format + "12s")
    COMMAND_ID = 0xC1
    uuid: bytes = b"\0" * 12


@dataclasses.dataclass
class ProgramFeederFloorAddressCommand(Command):
    FORMAT = Struct(Command.FORMAT.format + "12sB")
    COMMAND_ID = 0xC2
    uuid: bytes = b"\0" * 12
    addr: int = 0


@dataclasses.dataclass
class FindUninitializedFeedersCommand(Command):
    COMMAND_ID = 0xC3


class ResponseStatus(enum.IntEnum):
    OK = 0x0
    WRONG_FEEDER_ID = 0x1
    COULDNT_REACH = 0x2
    UNINITIALIZED_FEEDER = 0x3
    FEEDING_IN_PROGRESS = 0x4
    FAIL = 0x5
    TIMEOUT = 0xFE
    UNKNOWN = 0xFF


@dataclasses.dataclass
class Response(Header):
    FORMAT = Struct(Header.FORMAT.format + "B")
    status: ResponseStatus = ResponseStatus.OK


@dataclasses.dataclass
class GetFeederUUIDResponse(Response):
    FORMAT = Struct(Response.FORMAT.format + "12s")
    uuid: bytes = b"\0" * 12


@dataclasses.dataclass
class InitializeFeederResponse(Response):
    FORMAT = Struct(Response.FORMAT.format + "12s")
    uuid: bytes = b"\0" * 12


@dataclasses.dataclass
class GetProtocolVersionResponse(Response):
    FORMAT = Struct(Response.FORMAT.format + "B")
    version: int = 0


@dataclasses.dataclass
class MoveResponse(Response):
    FORMAT = Struct(Response.FORMAT.format + "H")
    expected_time: int = 0
