# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Low-level Photon protocol packets.

References:
- https://github.com/photonfirmware/photon/blob/08e6dde0df4faec6911b31d620de31bf39a99e0d/photon/src/PhotonFeederProtocol.h
"""

from __future__ import annotations

import enum
from collections.abc import Buffer
from dataclasses import dataclass
from typing import ClassVar, override

from .crc8 import crc8
from .packet import Packet


class SpecialAddress(enum.IntEnum):
    HOST = 0x0
    BROADCAST = 0xFF


class CommandID(enum.IntEnum):
    UNKNOWN = 0x0
    GET_FEEDER_UUID = 0x01
    INITIALIZE_FEEDER = 0x02
    GET_PROTOCOL_VERSION = 0x03
    MOVE_FORWARD = 0x04
    MOVE_BACKWARDS = 0x05
    MOVE_STATUS = 0x06
    VENDOR_OPTIONS = 0xBF
    GET_FEEDER_ADDRESS = 0xC0
    IDENTIFY_FEEDER = 0xC1
    PROGRAM_FEEDER_FLOOR_ADDRESS = 0xC2
    FIND_UNINITIALIZED_FEEDERS = 0xC3


@dataclass(kw_only=True, slots=True)
class Header(Packet, packet_format=">BBBBB"):
    to_addr: int = 0
    from_addr: int = 0
    packet_id: int = 0
    payload_len: int = 0
    crc: int = 0

    def calculate_crc(self, *, data: bytes | None = None):
        # Photon *leaves the crc* byte out of the calculation instead of
        # just calculating it with a value of zero. Yes, this affects the final
        # crc.
        without_crc = data or super(Header, self).pack()
        crc_bytes = without_crc[:4] + without_crc[5:]
        return crc8(crc_bytes)

    def calculate_payload_len(self):
        return self.packet_size - Header.packet_size

    @override
    def pack(self) -> bytes:
        self.payload_len = self.calculate_payload_len()
        self.crc = self.calculate_crc()
        return super(Header, self).pack()

    @override
    @classmethod
    def unpack(cls, data: bytes, *, validate_crc: bool = True, strict_len: bool = False):
        inst = super(Header, cls).unpack(data, strict_len=strict_len)

        if validate_crc:
            # NOTE: When validating the CRC here, we use the *whole* packet to allow for the check to pass when
            # decoding just the header.
            expected_crc = inst.calculate_crc(data=data)
            if inst.crc != expected_crc:
                msg = f"Expected crc {expected_crc:02x}, found {inst.crc:02x}"
                raise ValueError(msg)

        return inst


@dataclass(kw_only=True, slots=True)
class Command(Header, packet_format="+B"):
    COMMAND_ID: ClassVar[CommandID] = CommandID.UNKNOWN
    command_id: CommandID = CommandID.UNKNOWN

    def __post_init__(self):
        if self.command_id == CommandID.UNKNOWN:
            self.command_id = self.COMMAND_ID

    @classmethod
    def decode(cls, data: Buffer):
        data = bytes(data)
        command = Command.unpack(data, validate_crc=False)

        for cmdcls in [
            GetFeederUUIDCommand,
            InitializeFeederCommand,
            GetProtocolVersionCommand,
            MoveForwardCommand,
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

    @property
    def command_name(self) -> str:
        return self.COMMAND_ID.name


@dataclass(kw_only=True, slots=True)
class GetFeederUUIDCommand(Command):
    COMMAND_ID: ClassVar[CommandID] = CommandID.GET_FEEDER_UUID


@dataclass(kw_only=True, slots=True)
class InitializeFeederCommand(Command, packet_format="+12s"):
    COMMAND_ID: ClassVar[CommandID] = CommandID.INITIALIZE_FEEDER
    uuid: bytes = b"\0" * 12


@dataclass(kw_only=True, slots=True)
class GetProtocolVersionCommand(Command):
    COMMAND_ID: ClassVar[CommandID] = CommandID.GET_PROTOCOL_VERSION


@dataclass(kw_only=True, slots=True)
class MoveForwardCommand(Command, packet_format="+B"):
    COMMAND_ID: ClassVar[CommandID] = CommandID.MOVE_FORWARD
    distance: int = 0


@dataclass(kw_only=True, slots=True)
class MoveBackwardCommand(Command, packet_format="+B"):
    COMMAND_ID: ClassVar[CommandID] = CommandID.MOVE_BACKWARDS
    distance: int = 0


@dataclass(kw_only=True, slots=True)
class MoveStatusCommand(Command):
    COMMAND_ID: ClassVar[CommandID] = CommandID.MOVE_STATUS


@dataclass(kw_only=True, slots=True)
class VendorOptionsCommand(Command, packet_format="+20s"):
    COMMAND_ID: ClassVar[CommandID] = CommandID.VENDOR_OPTIONS
    options: bytes = b"\0" * 20


@dataclass(kw_only=True, slots=True)
class GetFeederAddressCommand(Command, packet_format="+12s"):
    COMMAND_ID: ClassVar[CommandID] = CommandID.GET_FEEDER_ADDRESS
    uuid: bytes = b"\0" * 12


@dataclass(kw_only=True, slots=True)
class IdentifyFeederCommand(Command, packet_format="+12s"):
    COMMAND_ID: ClassVar[CommandID] = CommandID.IDENTIFY_FEEDER
    uuid: bytes = b"\0" * 12


@dataclass(kw_only=True, slots=True)
class ProgramFeederFloorAddressCommand(Command, packet_format="+12sB"):
    COMMAND_ID: ClassVar[CommandID] = CommandID.PROGRAM_FEEDER_FLOOR_ADDRESS
    uuid: bytes = b"\0" * 12
    addr: int = 0


@dataclass(kw_only=True, slots=True)
class FindUninitializedFeedersCommand(Command):
    COMMAND_ID: ClassVar[CommandID] = CommandID.FIND_UNINITIALIZED_FEEDERS


class ResponseStatus(enum.IntEnum):
    OK = 0x0
    WRONG_FEEDER_ID = 0x1
    COULDNT_REACH = 0x2
    UNINITIALIZED_FEEDER = 0x3
    FEEDING_IN_PROGRESS = 0x4
    FAIL = 0x5
    TIMEOUT = 0xFE
    UNKNOWN = 0xFF


@dataclass(kw_only=True, slots=True)
class Response(Header, packet_format="+B"):
    status: ResponseStatus = ResponseStatus.OK

    @property
    def status_name(self) -> str:
        return ResponseStatus(self.status).name


@dataclass(kw_only=True, slots=True)
class GetFeederUUIDResponse(Response, packet_format="+12s"):
    uuid: bytes = b"\0" * 12


@dataclass(kw_only=True, slots=True)
class InitializeFeederResponse(Response, packet_format="+12s"):
    uuid: bytes = b"\0" * 12


@dataclass(kw_only=True, slots=True)
class GetProtocolVersionResponse(Response, packet_format="+B"):
    version: int = 0


@dataclass(kw_only=True, slots=True)
class MoveResponse(Response, packet_format="+H"):
    expected_time: int = 0
