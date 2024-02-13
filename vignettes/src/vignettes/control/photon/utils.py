# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import dataclasses
import struct


class Serializable:
    """
    Base class for packets that provides serialization to/from bytes using
    Python's struct module.
    """

    PACK_STRING: str = ""

    def pack(self) -> bytes:
        names = [field.name for field in dataclasses.fields(self)]  # type: ignore
        values = [getattr(self, name) for name in names]
        return struct.pack(self.PACK_STRING, *values)

    @classmethod
    def unpack(cls, data: bytes):
        # Remove trailing extra bytes to allow for decoding things like the
        # packet header from a longer packet.
        size = struct.calcsize(cls.PACK_STRING)
        if len(data) > size:
            data = data[:size]

        values = struct.unpack(cls.PACK_STRING, data)
        names = [field.name for field in dataclasses.fields(cls)]  # type: ignore
        kwargs = dict(zip(names, values, strict=True))

        return cls(**kwargs)


def crc8(data: bytes) -> int:
    # From: https://github.com/Jnesselr/RS485/blob/main/src/rs485/protocols/checksums/crc8_107.cpp
    crc = 0
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc ^= 0x1070 << 3
            crc <<= 1
    return (crc >> 8) & 0xFF
