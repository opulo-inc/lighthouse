# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from glimmer.common import color


def test_rgbi_to_hex():
    result = color.rgbi_to_hex(255, 255, 255)
    assert result == "#ffffff"
    result = color.rgbi_to_hex(0, 255, 0)
    assert result == "#00ff00"
    result = color.rgbi_to_hex(0, 0, 0)
    assert result == "#000000"


def test_rgbf_to_hex():
    result = color.rgbf_to_hex(1.0, 1.0, 1.0)
    assert result == "#ffffff"
    result = color.rgbf_to_hex(0, 1.0, 0)
    assert result == "#00ff00"
    result = color.rgbf_to_hex(0, 0, 0)
    assert result == "#000000"


def test_hsvf_to_hex():
    result = color.hsvf_to_hex(0, 0, 1.0)
    assert result == "#ffffff"
    result = color.hsvf_to_hex(0.5, 1.0, 1.0)
    assert result == "#00ffff"
    result = color.hsvf_to_hex(0, 0, 0)
    assert result == "#000000"


def test_colorwheel():
    wheel = color.ColorWheel()

    assert wheel.next() == "#ff0000"
    assert wheel.next() == "#ff4c00"
