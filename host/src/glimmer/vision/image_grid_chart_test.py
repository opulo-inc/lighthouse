# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from glimmer.common import colormaps
from glimmer.common.testing.image_diff import assert_images
from glimmer.vision.image_grid_chart import ImageGridChart

from ._test_helpers import load_coins_image


def test_basic():
    chart = ImageGridChart(columns=2, rows=2, cell_size=(100, 100))

    for x in range(2):
        for y in range(2):
            chart.draw_cell(x, y)

    result = chart.draw()
    assert_images("auto", result)


def test_with_labels():
    chart = ImageGridChart(
        column_labels=["one", "two"],
        row_labels=["one", "two"],
        columns=2,
        rows=2,
        cell_size=(100, 100),
    )

    for x in range(2):
        for y in range(2):
            chart.draw_cell(x, y)

    result = chart.draw()
    assert_images("auto", result)


def test_with_really_long_labels():
    chart = ImageGridChart(
        column_labels=["one", "beyond the shadow you settle for, there is a miracle, illuminated"],
        row_labels=["one", "this is the ritual to lead you on, your friends will meet him when you're gone"],
        columns=2,
        rows=2,
        cell_size=(100, 100),
    )

    for x in range(2):
        for y in range(2):
            chart.draw_cell(x, y)

    result = chart.draw()
    assert_images("auto", result, tolerance=100)


def test_with_cell_labels():
    chart = ImageGridChart(
        column_labels=["one", "two"],
        row_labels=["one", "two"],
        columns=2,
        rows=2,
        cell_size=(100, 100),
        cell_have_labels=True,
    )

    for x in range(2):
        for y in range(2):
            chart.draw_cell(x, y, label=f"({x}, {y})")

    result = chart.draw()
    assert_images("auto", result)


def test_with_big_borders():
    chart = ImageGridChart(
        column_labels=["one", "two", "three", "four"],
        row_labels=["one", "two", "three", "four"],
        columns=4,
        rows=4,
        cell_size=(100, 100),
        cell_have_labels=True,
        border_size=20,
    )

    for x in range(4):
        for y in range(4):
            chart.draw_cell(x, y, label=f"({x}, {y})")

    result = chart.draw()
    assert_images("auto", result)


def test_kitchen_sink():
    img = load_coins_image()
    colormap = colormaps.qualitative_light()
    chart = ImageGridChart(
        column_labels=["one", "two", "three", "four"],
        row_labels=["one", "two", "three", "four"],
        columns=4,
        rows=4,
        cell_size=(100, 100),
        cell_have_labels=True,
        border_size=10,
    )

    for x in range(4):
        for y in range(4):
            n = (y * 4) + x
            chart.draw_cell(
                x,
                y,
                image=img,
                label=f"({x}, {y})",
                label_color=colormaps.nth(colormap, n),
                border_color=colormaps.nth(colormap, 100 + n),
                border_size=chart.border_size * (n / (4 * 4)),
            )

    result = chart.draw()
    assert_images("auto", result)
