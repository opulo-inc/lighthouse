# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from math import floor

import numpy as np

from glimmer.common import canvas2d, resources
from glimmer.common.math import Vec2D
from glimmer.common.math.angle import Angle
from glimmer.common.math.bbox2d import BBox2D
from glimmer.common.math.obbox2d import OBBox2D
from glimmer.common.testing import assert_images

from .annotation import Annotator
from .camera_pose import CameraPose
from .image import VisionImage


def load_coins_image():
    src = resources.read_image("images/coins.jpg")
    pose = CameraPose.create_from_known_properties(
        position=Vec2D(100, 100),
        image_size=(src.width, src.height),
        pixels_per_mm=10,
    )
    return VisionImage(src, camera_pose=pose)


def test_draw_camera_pose():
    camera = CameraPose.create_from_known_properties(image_size=(100, 100), pixels_per_mm=10, position=(5, 5))

    img = canvas2d.ImageBitmap.create(100, 100, fill=(1, 1, 1, 1))
    ann = Annotator(img, camera_pose=camera)
    ann.draw_camera_pose()

    assert_images("auto", ann)


def test_draw_label_px():
    coins = load_coins_image()
    ann = Annotator(coins)
    ann.draw_label_px(10, 10, "hello, world")
    assert_images("auto", ann)


def test_draw_label_spaces():
    coins = load_coins_image()

    ann1 = Annotator(coins)
    ann1.draw_label(101, 101, "hello, world", space="world")
    ann2 = Annotator(coins)
    ann2.draw_label(1, 1, "hello, world", space="camera")

    assert_images(ann1, ann2)
    assert_images("auto", ann1)


def test_draw_polyline_px():
    coins = load_coins_image()
    ann = Annotator(coins)
    ann.draw_polyline_px([(10, 10), (100, 100), (200, 20)])
    assert_images("auto", ann)


def test_draw_polyline_spaces():
    coins = load_coins_image()

    ann1 = Annotator(coins)
    ann1.draw_polyline([(100, 100), (105, 105), (105, 95), (0, 0)], space="world")
    ann2 = Annotator(coins)
    ann2.draw_polyline([(0, 0), (5, 5), (5, -5), (-100, -100)], space="camera")

    assert_images(ann1, ann2)
    assert_images("auto", ann1)


def test_draw_rect_px():
    coins = load_coins_image()
    ann = Annotator(coins)
    ann.draw_rect_px(BBox2D((10, 10), (50, 50)))
    ann.draw_rect_px(BBox2D((40, 40), (150, 200)), label="rect 2")
    assert_images("auto", ann)


def test_draw_rect_spaces():
    coins = load_coins_image()

    ann1 = Annotator(coins)
    ann1.draw_rect(BBox2D((90, 90), (110, 110)), label="rect", space="world")

    ann2 = Annotator(coins)
    ann2.draw_rect(BBox2D((-10, -10), (10, 10)), label="rect", space="camera")

    assert_images(ann1, ann2)
    assert_images("auto", ann1)


def test_draw_rotated_rect_px():
    coins = load_coins_image()
    ann = Annotator(coins)
    ann.darken(0.8)

    for n, angle in enumerate(np.linspace(-360, +360, num=24)):
        x = 80 + (120 * (n % 6))
        y = 80 + (140 * floor(n / 6))
        ann.draw_rotated_rect_px(OBBox2D((x, y), (75, 50), Angle(degrees=angle)), label=f"{angle:.0f} deg")

    assert_images("auto", ann)


def test_draw_rotated_rect_spaces():
    coins = load_coins_image()

    ann1 = Annotator(coins)
    ann1.darken(0.8)
    ann1.draw_rotated_rect(OBBox2D((100, 100), (20, 10), Angle(degrees=0)), label="rect 0", space="world")
    ann1.draw_rotated_rect(OBBox2D((100, 100), (20, 10), Angle(degrees=45)), label="rect 1", space="world")

    ann2 = Annotator(coins)
    ann2.darken(0.8)
    ann2.draw_rotated_rect(OBBox2D((0, 0), (20, 10), Angle(degrees=0)), label="rect 0", space="camera")
    ann2.draw_rotated_rect(OBBox2D((0, 0), (20, 10), Angle(degrees=45)), label="rect 1", space="camera")

    assert_images(ann1, ann2)
    assert_images("auto", ann1)


def test_draw_circle_px():
    coins = load_coins_image()
    ann = Annotator(coins)
    ann.draw_circle_px(100, 100, 50, label="circle")
    assert_images("auto", ann)


def test_draw_circle_spaces():
    coins = load_coins_image()

    ann1 = Annotator(coins)
    ann1.draw_circle(101, 101, 5, label="circle", space="world")
    ann2 = Annotator(coins)
    ann2.draw_circle(1, 1, 5, label="circle", space="camera")

    assert_images(ann1, ann2)
    assert_images("auto", ann1)


def test_draw_circle_marker_px():
    coins = load_coins_image()
    ann = Annotator(coins)
    ann.draw_circle_marker_px(100, 100, 50, label="circle")
    assert_images("auto", ann)


def test_draw_circle_marker_spaces():
    coins = load_coins_image()

    ann1 = Annotator(coins)
    ann1.draw_circle_marker(101, 101, 5, label="circle", space="world")
    ann2 = Annotator(coins)
    ann2.draw_circle_marker(1, 1, 5, label="circle", space="camera")

    assert_images(ann1, ann2)
    assert_images("auto", ann1)


def test_draw_crosshairs_px():
    coins = load_coins_image()
    ann = Annotator(coins)
    ann.draw_crosshairs_px(100, 100)
    assert_images("auto", ann)


def test_draw_crosshairs_spaces():
    coins = load_coins_image()

    ann1 = Annotator(coins)
    ann1.draw_crosshairs(101, 101, space="world")
    ann2 = Annotator(coins)
    ann2.draw_crosshairs(1, 1, space="camera")

    assert_images(ann1, ann2)
    assert_images("auto", ann1)


def test_draw_grid_px():
    coins = load_coins_image()
    ann = Annotator(coins)
    ann.draw_grid_px(center=Vec2D(coins.width / 2, coins.height / 2), spacing=100)
    assert_images("auto", ann)


def test_draw_grid_spaces():
    coins = load_coins_image()

    ann1 = Annotator(coins)
    ann1.draw_grid(center=Vec2D(100, 100), spacing=10, space="world")
    ann2 = Annotator(coins)
    ann2.draw_grid(center=Vec2D(0, 0), spacing=10, space="camera")

    assert_images(ann1, ann2)
    assert_images("auto", ann1)


def test_draw_arrow_px():
    coins = load_coins_image()
    ann = Annotator(coins)
    ann.draw_arrow_px((10, 10), (100, 100), label="arrow")
    assert_images("auto", ann)


def test_draw_arrow_spaces():
    coins = load_coins_image()

    ann1 = Annotator(coins)
    ann1.draw_arrow((101, 101), (110, 110), label="arrow", space="world")
    ann2 = Annotator(coins)
    ann2.draw_arrow((1, 1), (10, 10), label="arrow", space="camera")

    assert_images(ann1, ann2)
    assert_images("auto", ann1)


def test_draw_reticle_marker_px():
    coins = load_coins_image()
    ann = Annotator(coins)
    ann.darken(0.5)
    for xn in range(7):
        for yn in range(6):
            x = 60 + (100 * xn)
            y = 30 + (100 * yn)
            n = (yn * 7) + xn
            r = 5 + n
            direction = Vec2D(1, 0).rotate(Angle(degrees=n * 15))
            ann.draw_reticle_marker_px(position=(x, y), direction=direction, radius=r, label=f"{n}")
    assert_images("auto", ann)


def test_draw_reticle_marker_spaces():
    coins = load_coins_image()
    ann = Annotator(coins)
    ann.darken(0.5)
    for xn in range(7):
        for yn in range(6):
            x = 70 + (10 * xn)
            y = 75 + (10 * yn)
            n = (yn * 7) + xn
            r = 1 + n * 0.05
            direction = Angle(degrees=n * 15)
            ann.draw_reticle_marker(
                space="world",
                position=(x, y),
                direction=direction,
                radius=r,
                label=f"{n}",
            )
    assert_images("auto", ann)


def test_darken():
    coins = load_coins_image()
    ann = Annotator(coins)
    ann.darken(0.5)
    assert_images("auto", ann)


def test_zoom_px():
    coins = load_coins_image()
    ann = Annotator(coins)
    ann.draw_crosshairs(0, 0, color="#0f0", space="camera")
    ann.draw_circle_marker(1, 1, radius=3, color="#0f0", space="camera")
    ann.zoom_px(3)
    ann.draw_crosshairs(0, 0, color="#f00", space="camera")
    ann.draw_circle_marker(1, 1, radius=3, color="#f00", space="camera")

    # NOTE: The circle is intentionally offset from the crosshairs!
    assert_images("auto", ann, 100)


def test_zoom_non_center():
    coins = load_coins_image()
    x, y = -18, -19
    ann = Annotator(coins)
    ann.draw_crosshairs(x, y, color="#0f0", space="camera")
    ann.draw_circle_marker(x + 1, y + 1, radius=3, color="#0f0", space="camera")
    ann.zoom(2, center=(x, y), space="camera")
    ann.draw_crosshairs(x, y, color="#f00", space="camera")
    ann.draw_circle_marker(x + 1, y + 1, radius=3, color="#f00", space="camera")

    # NOTE: The circle is intentionally offset from the crosshairs!
    assert_images("auto", ann, 100)
