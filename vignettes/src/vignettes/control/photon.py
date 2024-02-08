# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import dataclasses
import struct


class Struct:
    PACK_STRING: str = ""

    def pack(self) -> bytes:
        values = [getattr(self, field.name) for field in dataclasses.fields(self)]  # type: ignore
        return struct.pack(self.PACK_STRING, *values)


@dataclasses.dataclass
class PacketHeader(Struct):
    PACK_STRING = ">BBBBB"

    to_addr: int
    from_addr: int
    packet_id: int
    payload_len: int
    crc: int

    def pack(self) -> bytes:
        self.payload_len = struct.calcsize(self.PACK_STRING) - struct.calcsize(PacketHeader.PACK_STRING)
        self.crc = 0
        without_crc = super().pack()

        # Photon *leaves the crc* byte out of the calculation instead of
        # just calculating it with a value of zero. Yes, this affects the final
        # crc.
        crc_bytes = without_crc[:4] + without_crc[5:]
        self.crc = crc8(crc_bytes)

        return super().pack()


@dataclasses.dataclass
class CommandPacket(PacketHeader):
    PACK_STRING = PacketHeader.PACK_STRING + "B"
    COMMAND_ID = 0x00

    command_id: int

    def __post_init__(self):
        self.command_id = self.COMMAND_ID


@dataclasses.dataclass
class GetIDCommand(CommandPacket):
    COMMAND_ID = 0x01


@dataclasses.dataclass
class InitializeCommand(CommandPacket):
    PACK_STRING = CommandPacket.PACK_STRING + "12s"
    COMMAND_ID = 0x02

    uuid: bytes


@dataclasses.dataclass
class GetVersionCommand(CommandPacket):
    COMMAND_ID = 0x03


@dataclasses.dataclass
class MoveFowardCommand(CommandPacket):
    PACK_STRING = CommandPacket.PACK_STRING + "B"
    COMMAND_ID = 0x04

    distance: int


@dataclasses.dataclass
class MoveBackwardCommand(CommandPacket):
    PACK_STRING = CommandPacket.PACK_STRING + "B"
    COMMAND_ID = 0x05

    distance: int


@dataclasses.dataclass
class MoveStatusCommand(CommandPacket):
    COMMAND_ID = 0x06


@dataclasses.dataclass
class VendorOptionsCommand(CommandPacket):
    PACK_STRING = CommandPacket.PACK_STRING + "20s"
    COMMAND_ID = 0xBF

    options: bytes


@dataclasses.dataclass
class GetAddressCommand(CommandPacket):
    PACK_STRING = CommandPacket.PACK_STRING + "12s"
    COMMAND_ID = 0xC0

    uuid: bytes


@dataclasses.dataclass
class IdentifyCommand(CommandPacket):
    PACK_STRING = CommandPacket.PACK_STRING + "12s"
    COMMAND_ID = 0xC1

    uuid: bytes


@dataclasses.dataclass
class ProgramFloorAddressCommand(CommandPacket):
    PACK_STRING = CommandPacket.PACK_STRING + "12sB"
    COMMAND_ID = 0xC2

    uuid: bytes
    addr: int


@dataclasses.dataclass
class FindUninitializedCommand(CommandPacket):
    COMMAND_ID = 0xC3


def crc8(data: bytes) -> int:
    # From: https://github.com/Jnesselr/RS485/blob/main/src/rs485/protocols/checksums/crc8_107.cpp
    # x^8 + x^2 + x + 1
    crc = 0
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc ^= 0x1070 << 3
            crc <<= 1
    return (crc >> 8) & 0xFF


if __name__ == "__main__":
    print(
        InitializeCommand(
            to_addr=1,
            from_addr=2,
            packet_id=0,
            payload_len=0,
            crc=0,
            command_id=0,
            uuid=bytes([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]),
        ).pack()
    )
