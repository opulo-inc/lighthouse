# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Driver for communicating with the PCA9545A i2c multiplexer

See https://www.nxp.com/docs/en/data-sheet/PCA9545A_45B_45C.pdf
"""

from glimmer.subsystems.machineio import AbstractI2CIO


class PCA9545A:
    # A1 low, A0 low
    ADDRESS_0X70 = 0x70
    # A1 low, A0 high
    ADDRESS_0X71 = 0x71
    # A1 high, A0 low
    ADDRESS_0X72 = 0x72
    # A1 high, A0 high
    ADDRESS_0X73 = 0x73

    def __init__(self, i2c: AbstractI2CIO, addr: int = ADDRESS_0X70):
        super().__init__()
        self.i2c = i2c
        self.addr = addr

    def select_channels(self, *, ch0: bool, ch1: bool, ch2: bool, ch3: bool):
        reg = 0
        if ch0:
            reg |= 0b1
        if ch1:
            reg |= 0b10
        if ch2:
            reg |= 0b100
        if ch3:
            reg |= 0b1000

        self.i2c.send(addr=self.addr, data=bytes([reg]))

    def select_channel(self, which: int):
        assert which < 4
        reg = 0b1 << which
        self.i2c.send(addr=self.addr, data=bytes([reg]))
