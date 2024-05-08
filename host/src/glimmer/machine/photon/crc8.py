# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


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
