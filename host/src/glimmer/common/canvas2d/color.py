# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helpers for dealing with color values."""

import colorsys
import functools
import math
import re
from typing import Literal

from .types import Color4f, ColorValue


def ensure_color4f(color: Color4f | ColorValue) -> Color4f:
    if isinstance(color, str):
        return css_color_to_rgba_4f_cached(color)
    return color


def oklch_to_rgba_4f(l: float, c: float, h: float, a: float) -> Color4f:  # noqa: E741
    """Converts Oklch color to sRGB color.

    Refs:
    - https://bottosson.github.io/posts/oklab/#converting-from-linear-srgb-to-oklab
    """
    h_rad = math.radians(h)
    lab_a = math.cos(h_rad) * c
    lab_b = math.sin(h_rad) * c

    l_ = l + 0.3963377774 * lab_a + 0.2158037573 * lab_b
    m_ = l - 0.1055613458 * lab_a - 0.0638541728 * lab_b
    s_ = l - 0.0894841775 * lab_a - 1.2914855480 * lab_b

    l3 = math.pow(l_, 3)
    m3 = math.pow(m_, 3)
    s3 = math.pow(s_, 3)

    r = +4.0767416621 * l3 - 3.3077115913 * m3 + 0.2309699292 * s3
    g = -1.2684380046 * l3 + 2.6097574011 * m3 - 0.3413193965 * s3
    b = -0.0041960863 * l3 - 0.7034186147 * m3 + 1.7076147010 * s3

    r, g, b = (_clamp_0_1(_linear_rgb_to_srgb(c)) for c in (r, g, b))

    return r, g, b, a


def _linear_rgb_to_srgb(x):
    if x >= 0.0031308:
        return 1.055 * math.pow(x, 1.0 / 2.4) - 0.055
    return 12.92 * x


def rgba_4f_to_u8_tuple(r: float, g: float, b: float, a: float) -> tuple[int, int, int, int]:
    """Converts a Color4f to a tuple of four 8-bit values."""
    ri, gi, bi, ai = (int(c * 255) for c in (r, g, b, a))
    return ri, gi, bi, ai


def rgba_4f_to_hex(r: float, g: float, b: float, a: float) -> str:
    """Converts a Color4f to an RGBA hex string."""
    ri, gi, bi, ai = rgba_4f_to_u8_tuple(r, g, b, a)
    return f"#{ri:02x}{gi:02x}{bi:02x}{ai:02x}"


def hex_to_rgba_4f(val: str) -> Color4f:
    """Converts an RGB / RGBA hex value to a Color4f.

    Supported formats:
    - #f09
    - #f09a
    - #ff0099
    - #ff0099aa
    """
    val = val.removeprefix("#")

    a = "ff"
    match len(val):
        case 3:
            # three-value syntax #RGB
            r, g, b = (v * 2 for v in val)
        case 4:
            # four-value syntax #RGBA
            r, g, b, a = (v * 2 for v in val)
        case 6:
            # six-value syntax #RRGGBB
            r, g, b = val[:2], val[2:4], val[4:6]
        case 8:
            # eight-value syntax #RRGGBBAA
            r, g, b, a = val[:2], val[2:4], val[4:6], val[6:8]
        case _:
            msg = f"invalid hex color {val}"
            raise ValueError(msg)

    r, g, b, a = (int(c, 16) / 255 for c in (r, g, b, a))
    return r, g, b, a


_color_func_expr = re.compile(r"^(?P<func>(?:\w+?))\((?P<args>.+?)\)$")


def css_color_to_rgba_4f(value: str) -> Color4f:
    """Extremely limited implementation of css color value parsing.

    Supported formats:
    - #f09
    - #f09a
    - #ff0099
    - #ff0099aa
    - rgb(255 0 153)
    - rgb(255 0 153 / 80%)
    - hsl(150 30% 60%)
    - hsl(15deg 30% 60% / 80%)
    - oklch(90% 0.4 200deg)

    See:
    - https://developer.mozilla.org/en-US/docs/Web/CSS/color_value
    - https://drafts.csswg.org/css-color/#color-syntax
    """

    # RGB hex values
    if value.startswith("#"):
        return hex_to_rgba_4f(value)

    # Color function values
    if (match := _color_func_expr.match(value)) is not None:
        color_func, args = match.groups()

        args = args.split(" ")
        match len(args):
            case 3:
                # three-value syntax 0 255 127 or 10% 20% 90%
                channels = [*args, "100%"]
            case 5:
                # four-value syntax 0 255 127 / 10%
                c1, c2, c3, _, alpha = args
                channels = [c1, c2, c3, alpha]
            case _:
                msg = f"invalid color function arguments {value}"
                raise ValueError(msg)

        match color_func.lower():
            case "rgb" | "rgba":
                return _css_rgb_color_func(*channels)
            case "hsl" | "hsla":
                return _css_hsl_color_func(*channels)
            case "oklch":
                return _css_oklch_color_func(*channels)
            case _:
                msg = f"invalid color function {value}"
                raise ValueError(msg)

    msg = f"invalid color {value}, expected either RGB hex or color function value"
    raise ValueError(msg)


@functools.lru_cache(maxsize=128)
def css_color_to_rgba_4f_cached(value: str) -> Color4f:
    return css_color_to_rgba_4f(value)


def _css_rgb_color_func(r: str, g: str, b: str, a: str) -> Color4f:
    resolved: list[float] = []

    for c in (r, g, b):
        val, vtype = _css_number_or_percentage(c)
        if vtype == "number":
            val = val / 255
        resolved.append(val)

    rf, gf, bf = resolved
    af = _clamp_0_1(_css_number_or_percentage(a)[0])
    return rf, gf, bf, af


def _css_hsl_color_func(h: str, s: str, l: str, a: str) -> Color4f:  # noqa: E741
    hf = _css_angle_or_number(h)
    sf = _clamp_0_1(_css_percentage(s))
    lf = _clamp_0_1(_css_percentage(l))
    af = _clamp_0_1(_css_number_or_percentage(a)[0])

    r, g, b = colorsys.hls_to_rgb(hf / 360, lf, sf)
    return r, g, b, af


def _css_oklch_color_func(l: str, c: str, h: str, a: str) -> Color4f:  # noqa: E741
    lf = _clamp_0_1(_css_number_or_percentage(l)[0])

    cf, ctype = _css_number_or_percentage(c)

    if ctype == "percentage":
        # 100% is equal to 0.4
        cf = cf * 0.4

    hf = _css_angle_or_number(h)
    af = _clamp_0_1(_css_number_or_percentage(a)[0])

    return oklch_to_rgba_4f(lf, cf, hf, af)


def _css_angle_or_number(value) -> float:
    value = value.removesuffix("deg")
    return float(value)


def _css_number_or_percentage(value) -> tuple[float, Literal["percentage", "number"]]:
    if value.endswith("%"):
        return _css_percentage(value), "percentage"
    return float(value), "number"


def _css_percentage(value: str):
    if not value.endswith("%"):
        msg = f"expected percentage, got {value}, did you forget the %?"
        raise ValueError(msg)
    return float(value[:-1]) / 100


def _clamp_0_1(val: float) -> float:
    return min(1, max(0, val))
