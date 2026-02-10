# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


"""Helpers for colormaps.

Refs:
- https://colorcet.com/
- https://matplotlib.org/stable/users/explain/colors/colormaps.html#overview
- https://cran.r-project.org/web/packages/Polychrome/vignettes/polychrome.html
- https://pratiman-91.github.io/colormaps/
"""

import functools
from collections.abc import Sequence
from typing import SupportsFloat, cast

import numpy as np
import numpy.typing as npt

from . import canvas2d, resources


def take(colormap: Sequence[str], num: int, *, reverse: bool = False) -> npt.NDArray[np.str_]:
    """Selects `num` equally-spaced colors from the colormap."""
    indexes = np.linspace(start=0, stop=len(colormap) - 1, num=num, dtype=int)
    colormap_as_array = np.array(colormap, dtype=str)

    if reverse:
        colormap_as_array = colormap_as_array[::-1]

    selected = colormap_as_array[indexes]

    return selected


def nth(colormap: Sequence[str], n: int, *, reverse: bool = False) -> str:
    """Returns the n-th color in the colormap, wrapping if necessary."""
    index = n % len(colormap)
    if reverse:
        index = -1 - index

    return colormap[index]


def normalized(
    colormap: Sequence[str],
    val: float,
    vmin: float = 0,
    vmax: float = 1,
    *,
    clip: bool = True,
    reverse: bool = False,
) -> str:
    """Returns the color for given value within the interval (vmin, vmax)."""
    if vmin > vmax:
        reverse = not reverse
        vmin, vmax = vmax, vmin

    if clip:
        val = np.clip(val, vmin, vmax)

    size = len(colormap) - 1
    index = cast(int, np.rint(np.interp(val, [vmin, vmax], [0, size])).astype(int))

    return nth(colormap, index, reverse=reverse)


def swatch(colormap: Sequence[str]) -> canvas2d.ImageBitmap:
    """Creates a swatch from the given colormap"""
    canvas = canvas2d.Canvas(len(colormap) + 1, 1)
    ctx = canvas.get_context()

    for x, c in enumerate(colormap):
        ctx.fill_style = c
        ctx.fill_rect(x, 0, 1, 1)

    return canvas.to_image()


def wheel(n: int, *, step: int = 1) -> str:
    """Shortcut function to return a qualitative color for the nth item in a set."""
    return nth(colormap=qualitative_rainbow_vivid(), n=n * step)


def map(
    colormap: Sequence[str],
    values: Sequence[SupportsFloat] | np.flatiter,
    *,
    vmin: float | None = None,
    vmax: float | None = None,
    reverse: bool = False,
) -> Sequence[str]:
    """Returns a sequence of colors for each value in a given sequence.

    This is essentially the same as:

    ```python
    colors = [normalized(colormap, val, vmin, vmax) for val in values]
    ```

    Just faster. :)
    """
    num_colors = len(colormap) - 1
    vals = np.array(values, dtype=float)
    minima = vmin if vmin is not None else np.min(vals)
    maxima = vmax if vmax is not None else np.max(vals)

    indexes_f = np.interp(vals, [minima, maxima], [0, num_colors])
    indexes_i = np.rint(indexes_f, out=np.zeros_like(vals, dtype=int), casting="unsafe")

    colormap_as_array = np.array(colormap, dtype=str)
    if reverse:
        colormap_as_array = colormap_as_array[::-1]

    return colormap_as_array[indexes_i]  # pyright: ignore[reportReturnType]


@functools.cache
def _load_colormap(name: str) -> list[str]:
    raw = resources.read_text(f"colormaps/{name}.colormap")
    colors = raw.splitlines()
    return colors


def linear_grayscale() -> list[str]:
    return _load_colormap("cet-l01")


def linear_heatmap() -> list[str]:
    return _load_colormap("cet-l03")


def linear_blue_magenta_yellow() -> list[str]:
    return _load_colormap("cet-l08")


def linear_black_red() -> list[str]:
    return _load_colormap("cet-l13")


def linear_black_green() -> list[str]:
    return _load_colormap("cet-l14")


def linear_black_blue() -> list[str]:
    return _load_colormap("cet-l15")


def linear_white_orange_red_blue() -> list[str]:
    return _load_colormap("cet-l17")


def linear_white_cyan_magenta_red() -> list[str]:
    return _load_colormap("cet-l19")


def diverging_blue_white_red() -> list[str]:
    return _load_colormap("cet-d01a")


def diverging_blue_black_red() -> list[str]:
    return _load_colormap("cet-d04")


def diverging_blue_white_green() -> list[str]:
    return _load_colormap("cet-d13")


def cyclic_magenta_yellow_green_blue() -> list[str]:
    return _load_colormap("cet-c2")


def cyclic_white_red_white_blue() -> list[str]:
    return _load_colormap("cet-c4")


def cyclic_grayscale() -> list[str]:
    return _load_colormap("cet-c5")


def cyclic_six_color() -> list[str]:
    return _load_colormap("cet-c6")


def cyclic_yellow_magenta_cyan_green() -> list[str]:
    return _load_colormap("cet-c7")


def isoluminant_blue_green_orange() -> list[str]:
    return _load_colormap("cet-i1")


def isoluminant_blue_pink() -> list[str]:
    return _load_colormap("cet-i3")


def qualitative_rainbow() -> list[str]:
    return _load_colormap("cet-r1")


def qualitative_rainbow_vivid() -> list[str]:
    return _load_colormap("cet-r4")


def qualitative_alphabet() -> list[str]:
    return _load_colormap("polychrome-alphabet")


def qualitative_dark() -> list[str]:
    return _load_colormap("polychrome-dark24")


def qualitative_light() -> list[str]:
    return _load_colormap("polychrome-light24")


def qualitative_glasbey() -> list[str]:
    return _load_colormap("polychrome-glasbey")


def qualitative_sasha() -> list[str]:
    """22 distinct colors.

    Ref:
    - https://sashamaps.net/docs/resources/20-colors/
    """
    return _load_colormap("sasha")


def qualitative_kelly() -> list[str]:
    return _load_colormap("kelly")
