# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from .color import css_color_to_rgba, ensure_color4f, hex_to_rgba, oklch_to_rgba, rgba_to_hex


def test_hex_to_rgba():
    assert hex_to_rgba("abc") == pytest.approx((0.66, 0.73, 0.8, 1.0), abs=0.01)
    assert hex_to_rgba("abc9") == pytest.approx((0.66, 0.73, 0.8, 0.6), abs=0.01)
    assert hex_to_rgba("aabbcc") == pytest.approx((0.66, 0.73, 0.8, 1.0), abs=0.01)
    assert hex_to_rgba("aabbcc99") == pytest.approx((0.66, 0.73, 0.8, 0.6), abs=0.01)
    assert hex_to_rgba("#abc") == pytest.approx((0.66, 0.73, 0.8, 1.0), abs=0.01)
    assert hex_to_rgba("#abc9") == pytest.approx((0.66, 0.73, 0.8, 0.6), abs=0.01)
    assert hex_to_rgba("#aabbcc") == pytest.approx((0.66, 0.73, 0.8, 1.0), abs=0.01)
    assert hex_to_rgba("#aabbcc99") == pytest.approx((0.66, 0.73, 0.8, 0.6), abs=0.01)


def test_rgba_to_hex():
    assert rgba_to_hex(0.67, 0.735, 0.8, 1.0) == "#aabbccff"
    assert rgba_to_hex(0.67, 0.735, 0.8, 0.6) == "#aabbcc99"


def test_oklch_to_rgba():
    assert oklch_to_rgba(0, 0, 0, 1) == pytest.approx((0, 0, 0, 1), abs=0.01)
    assert oklch_to_rgba(0.5, 0.2, 0, 1) == pytest.approx((180 / 255, 6 / 255, 95 / 255, 1), abs=0.01)
    assert oklch_to_rgba(0.5, 0.2, 270, 1) == pytest.approx((59 / 255, 81 / 255, 211 / 255, 1), abs=0.01)


def test_ensure_color4f():
    assert ensure_color4f((1, 0, 0, 1)) == (1, 0, 0, 1)
    assert ensure_color4f("#FF0000FF") == (1, 0, 0, 1)


def test_css_color_to_rgba():
    assert css_color_to_rgba("#F0F") == (1, 0, 1, 1)
    assert css_color_to_rgba("#F0FF") == (1, 0, 1, 1)
    assert css_color_to_rgba("#FF00FFFF") == (1, 0, 1, 1)
    assert css_color_to_rgba("rgb(255 0 255)") == (1, 0, 1, 1)
    assert css_color_to_rgba("rgb(100% 0% 100%)") == (1, 0, 1, 1)
    assert css_color_to_rgba("rgb(100% 0 255 / 0.5)") == (1, 0, 1, 0.5)
    assert css_color_to_rgba("rgb(100% 0 255 / 50%)") == (1, 0, 1, 0.5)
    assert css_color_to_rgba("hsl(180 50% 50% / 50%)") == pytest.approx((64 / 255, 191 / 255, 191 / 255, 0.5), abs=0.01)
    assert css_color_to_rgba("hsl(180deg 50% 50% / 50%)") == pytest.approx(
        (64 / 255, 191 / 255, 191 / 255, 0.5), abs=0.01
    )
    assert css_color_to_rgba("oklch(50% 0.2 270deg)") == pytest.approx((59 / 255, 81 / 255, 211 / 255, 1), abs=0.01)
    assert css_color_to_rgba("oklch(0.5 50% 270)") == pytest.approx((59 / 255, 81 / 255, 211 / 255, 1), abs=0.01)
