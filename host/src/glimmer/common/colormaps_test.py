# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from collections.abc import Callable

import pytest

from . import colormaps, resources


def test_basic():
    # Just verifies that the loading functionality is working.
    assert len(colormaps.qualitative_sasha()) == 22


def test_take():
    source_colors = colormaps.linear_grayscale()
    colors = colormaps.take(source_colors, 32)
    assert len(colors) == 32
    assert colors[0] == source_colors[0]
    assert colors[-1] == source_colors[-1]

    colors = colormaps.take(source_colors, 32, reverse=True)
    assert len(colors) == 32
    assert colors[0] == source_colors[-1]
    assert colors[-1] == source_colors[0]


def test_nth():
    colors = colormaps.linear_grayscale()
    assert colormaps.nth(colors, 0) == colors[0]
    assert colormaps.nth(colors, len(colors)) == colors[0]
    assert colormaps.nth(colors, len(colors) + 1) == colors[1]
    assert colormaps.nth(colors, 0, reverse=True) == colors[-1]
    assert colormaps.nth(colors, len(colors) - 1, reverse=True) == colors[0]
    assert colormaps.nth(colors, len(colors), reverse=True) == colors[-1]


def test_normalized():
    colors = colormaps.linear_grayscale()
    assert colormaps.normalized(colors, 0) == colors[0]
    assert colormaps.normalized(colors, 1) == colors[-1]
    assert colormaps.normalized(colors, -1, vmin=-1, vmax=1) == colors[0]
    assert colormaps.normalized(colors, 1, vmin=-1, vmax=1) == colors[-1]
    assert colormaps.normalized(colors, 1, vmin=1, vmax=0) == colors[0]
    assert colormaps.normalized(colors, 0, vmin=1, vmax=0) == colors[-1]
    assert colormaps.normalized(colors, 2, clip=True) == colors[-1]
    assert colormaps.normalized(colors, -2, clip=True) == colors[0]
    assert colormaps.normalized(colors, 0, reverse=True) == colors[-1]
    assert colormaps.normalized(colors, 1, reverse=True) == colors[0]


def test_map():
    colors = colormaps.linear_grayscale()
    values = [0, 100, 50]

    results = colormaps.map(colors, values)
    assert results[0] == colors[0]
    assert results[1] == colors[-1]
    assert results[2] not in (colors[0], colors[-1])

    results = colormaps.map(colors, values, vmax=50)
    assert results[0] == colors[0]
    assert results[1] == colors[-1]
    assert results[2] == colors[-1]


@pytest.mark.parametrize(
    "fn",
    [
        colormaps.linear_grayscale,
        colormaps.linear_heatmap,
        colormaps.linear_blue_magenta_yellow,
        colormaps.linear_black_red,
        colormaps.linear_black_green,
        colormaps.linear_black_blue,
        colormaps.linear_white_orange_red_blue,
        colormaps.linear_white_cyan_magenta_red,
        colormaps.diverging_blue_white_red,
        colormaps.diverging_blue_black_red,
        colormaps.diverging_blue_white_green,
        colormaps.cyclic_magenta_yellow_green_blue,
        colormaps.cyclic_white_red_white_blue,
        colormaps.cyclic_grayscale,
        colormaps.cyclic_six_color,
        colormaps.cyclic_yellow_magenta_cyan_green,
        colormaps.isoluminant_blue_green_orange,
        colormaps.isoluminant_blue_pink,
        colormaps.qualitative_rainbow,
        colormaps.qualitative_rainbow_vivid,
        colormaps.qualitative_alphabet,
        colormaps.qualitative_dark,
        colormaps.qualitative_light,
        colormaps.qualitative_glasbey,
        colormaps.qualitative_sasha,
        colormaps.qualitative_kelly,
    ],
)
def test_swatches(fn: Callable[..., list[str]]):
    name = fn.__name__
    colors = fn()
    swatch = colormaps.swatch(colors)
    swatch.save(resources.package_path(f"colormaps/swatches/{name}.webp"))
