# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


"""Helpers for working with colors"""

import colorsys
from typing import override


def rgbi_to_hex(r: int, g: int, b: int) -> str:
    """Converts an RGB integer tuple (0-255) to a hex string."""
    return f"#{r:02x}{g:02x}{b:02x}"


def rgbf_to_hex(r: float, g: float, b: float) -> str:
    """Converts an RGB float tuple (0-1) to a hex string."""
    return rgbi_to_hex(int(r * 255), int(g * 255), int(b * 255))


def hsvf_to_hex(h: float, s: float = 1, v: float = 1):
    """Converts an HSV float tuple (0-1) to a hex string."""
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    return rgbf_to_hex(r, g, b)


class ColorWheel:
    """Cycles through hues each time it's invoked, useful for colorizing things
    like request and connections."""

    def __init__(self, hue_step=0.05) -> None:
        super().__init__()
        self.hue = 0
        self.hue_step = hue_step

    def next(self):
        color = hsvf_to_hex(h=self.hue, s=1, v=1)
        self.hue += self.hue_step
        return color

    def __rich__(self):
        return f"[{self.next()}]"

    @override
    def __str__(self):
        return self.__rich__()
