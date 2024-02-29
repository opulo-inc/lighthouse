# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import dataclasses
import enum
import struct

from .utils import Serializable, crc8


@dataclasses.dataclass
class Header(Serializable):
    PACK_STRING = ">BBBBB"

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
        return struct.calcsize(self.PACK_STRING) - struct.calcsize(Header.PACK_STRING)

    def pack(self) -> bytes:
        self.payload_len = self.calculate_payload_len()
        self.crc = self.calculate_crc()
        return super().pack()

    @classmethod
    def unpack(cls, data: bytes, *, validate_crc: bool = True):
        inst = super().unpack(data)

        if validate_crc:
            expected_crc = inst.calculate_crc()
            if inst.crc != expected_crc:
                msg = f"Expected crc {expected_crc:02x}, found {inst.crc:02x}"
                raise ValueError(msg)

        return inst


@dataclasses.dataclass
class Command(Header):
    PACK_STRING = Header.PACK_STRING + "B"
    COMMAND_ID = 0x00

    command_id: int = 0

    def __post_init__(self):
        if not self.command_id:
            self.command_id = self.COMMAND_ID

    @classmethod
    def decode(cls, data: bytes):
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
    PACK_STRING = Command.PACK_STRING + "12s"
    COMMAND_ID = 0x02

    uuid: bytes = b"\0" * 12


@dataclasses.dataclass
class GetProtocolVersionCommand(Command):
    COMMAND_ID = 0x03


@dataclasses.dataclass
class MoveFowardCommand(Command):
    PACK_STRING = Command.PACK_STRING + "B"
    COMMAND_ID = 0x04

    distance: int = 0


@dataclasses.dataclass
class MoveBackwardCommand(Command):
    PACK_STRING = Command.PACK_STRING + "B"
    COMMAND_ID = 0x05

    distance: int = 0


@dataclasses.dataclass
class MoveStatusCommand(Command):
    COMMAND_ID = 0x06


@dataclasses.dataclass
class VendorOptionsCommand(Command):
    PACK_STRING = Command.PACK_STRING + "20s"
    COMMAND_ID = 0xBF

    options: bytes = b"\0" * 20


@dataclasses.dataclass
class GetFeederAddressCommand(Command):
    PACK_STRING = Command.PACK_STRING + "12s"
    COMMAND_ID = 0xC0

    uuid: bytes = b"\0" * 12


@dataclasses.dataclass
class IdentifyFeederCommand(Command):
    PACK_STRING = Command.PACK_STRING + "12s"
    COMMAND_ID = 0xC1

    uuid: bytes = b"\0" * 12


@dataclasses.dataclass
class ProgramFeederFloorAddressCommand(Command):
    PACK_STRING = Command.PACK_STRING + "12sB"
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
    PACK_STRING = Header.PACK_STRING + "B"

    status: ResponseStatus = ResponseStatus.OK


@dataclasses.dataclass
class GetFeederUUIDResponse(Response):
    PACK_STRING = Response.PACK_STRING + "12s"
    uuid: bytes = b"\0" * 12


@dataclasses.dataclass
class InitializeFeederResponse(Response):
    PACK_STRING = Response.PACK_STRING + "12s"
    uuid: bytes = b"\0" * 12


@dataclasses.dataclass
class GetProtocolVersionResponse(Response):
    PACK_STRING = Response.PACK_STRING + "B"
    version: int = 0


@dataclasses.dataclass
class MoveResponse(Response):
    PACK_STRING = Response.PACK_STRING + "H"
    expected_time: int = 0


if __name__ == "__main__":
    print(
        InitializeFeederCommand(
            to_addr=1,
            from_addr=2,
            uuid=bytes([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]),
        ).pack()
    )

    print(GetFeederUUIDResponse.unpack(bytes.fromhex("0001000DE3000026800B5055530420383037")))
