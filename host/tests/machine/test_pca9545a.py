# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from glimmer.services.machine._drivers.pca9545a import PCA9545A

from .utils import I2CStub


def test_select_channel():
    i2c = I2CStub()
    mux = PCA9545A(i2c)

    mux.select_channel(0)
    assert i2c.requests[-1] == (0x70, bytes([0b0000_0001]))
    mux.select_channel(1)
    assert i2c.requests[-1] == (0x70, bytes([0b0000_0010]))
    mux.select_channel(2)
    assert i2c.requests[-1] == (0x70, bytes([0b0000_0100]))
    mux.select_channel(3)
    assert i2c.requests[-1] == (0x70, bytes([0b0000_1000]))


def test_select_channels():
    i2c = I2CStub()
    mux = PCA9545A(i2c)

    mux.select_channels(ch0=True, ch1=True, ch2=True, ch3=True)
    assert i2c.requests[-1] == (0x70, bytes([0b0000_1111]))
    mux.select_channels(ch0=True, ch1=False, ch2=True, ch3=False)
    assert i2c.requests[-1] == (0x70, bytes([0b0000_0101]))
