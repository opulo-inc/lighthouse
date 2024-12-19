# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from glimmer.common.math import Vec2D
from glimmer.common.testing import resources
from glimmer.common.testing.image_diff import assert_images

from .annotation import Annotator


def load_coins_image():
    return resources.read_image("resources/coins.jpg")


def test_draw_grid():
    coins = load_coins_image()
    ann = Annotator(coins)
    ann.draw_grid(center=Vec2D(coins.width / 2, coins.height / 2), spacing=10)

    assert_images("resources/coins-grid.webp", ann, 10)


def test_darken():
    coins = load_coins_image()
    ann = Annotator(coins)
    ann.darken(0.5)
    ann.draw_grid(center=Vec2D(coins.width / 2, coins.height / 2), spacing=100)

    assert_images("resources/coins-darkened-grid.webp", ann, 10)


def test_circles():
    coins = load_coins_image()
    ann = Annotator(coins)
    ann.darken(0.5)

    for n in range(10):
        ann.draw_circle(
            x=coins.width * n / 10,
            y=coins.height / 2,
            radius=10 * n,
        )

    assert_images("resources/coins-circles.webp", ann, 10)
