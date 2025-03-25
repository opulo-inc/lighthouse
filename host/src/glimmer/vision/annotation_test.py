# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from math import floor

import numpy as np

from glimmer.common import canvas2d
from glimmer.common.canvas2d.helpers import stack_images
from glimmer.common.geometry import Angle, BBox2D, OBBox2D, Vec2D
from glimmer.common.testing import assert_images

from . import filters
from ._test_helpers import load_coins_image, load_fiducial_img
from .annotation import Annotator
from .camera_pose import CameraPose


def test_draw_camera_pose():
    camera = CameraPose.create_from_known_properties(image_size=(100, 100), pixels_per_mm=10, position=(5, 5))

    img = canvas2d.ImageBitmap.create(100, 100, fill=(1, 1, 1, 1))
    ann = Annotator(img, camera_pose=camera)
    ann.draw_camera_pose()

    assert_images("auto", ann)


def test_draw_label():
    coins = load_coins_image()

    ann1 = Annotator(coins)
    ann1.draw_label(101, 101, "hello, world", space="world")
    ann2 = Annotator(coins)
    ann2.draw_label(1, 1, "hello, world", space="camera")

    assert_images(ann1, ann2)
    assert_images("auto", ann1)


def test_draw_polyline():
    coins = load_coins_image()

    ann1 = Annotator(coins)
    ann1.draw_polyline([(100, 100), (105, 105), (105, 95), (0, 0)], space="world", stroke_color="auto")
    ann2 = Annotator(coins)
    ann2.draw_polyline([(0, 0), (5, 5), (5, -5), (-100, -100)], space="camera", stroke_color="auto")

    assert_images(ann1, ann2)
    assert_images("auto", ann1)


def test_draw_rect_marker():
    coins = load_coins_image()

    ann1 = Annotator(coins)
    ann1.draw_rect_marker(BBox2D((90, 90), (110, 110)), label="rect", space="world")

    ann2 = Annotator(coins)
    ann2.draw_rect_marker(BBox2D((-10, -10), (10, 10)), label="rect", space="camera")

    assert_images(ann1, ann2)
    assert_images("auto", ann1)


def test_draw_rotated_rect_marker():
    coins = load_coins_image()

    ann1 = Annotator(coins)
    ann1.darken(0.8)
    ann1.draw_rotated_rect_marker(OBBox2D((100, 100), (20, 10), Angle(degrees=0)), label="rect 0", space="world")
    ann1.draw_rotated_rect_marker(OBBox2D((100, 100), (20, 10), Angle(degrees=45)), label="rect 1", space="world")

    ann2 = Annotator(coins)
    ann2.darken(0.8)
    ann2.draw_rotated_rect_marker(OBBox2D((0, 0), (20, 10), Angle(degrees=0)), label="rect 0", space="camera")
    ann2.draw_rotated_rect_marker(OBBox2D((0, 0), (20, 10), Angle(degrees=45)), label="rect 1", space="camera")

    assert_images(ann1, ann2)
    assert_images("auto", ann1)


def test_draw_rotated_rect_marker_transformed():
    coins = load_coins_image()

    ann1 = Annotator(coins)
    ann1.darken(0.8)
    ann2 = Annotator(coins)
    ann2.darken(0.8)

    for n, angle in enumerate(np.linspace(-360, +360, num=36)):
        x = 80 + (120 * (n % 6))
        y = 100 + (90 * floor(n / 6))
        obb_image_space = OBBox2D((x, y), (80, 40), Angle(degrees=angle))
        obb_camera_space = obb_image_space.transform(coins.camera_pose.camera.reverse)
        ann1.draw_rotated_rect_marker(obb_image_space, label=f"{angle:.0f} deg")
        ann2.draw_rotated_rect_marker(obb_camera_space, label=f"{angle:.0f} deg", space="camera")

    # NOTE: ann1 and ann2 won't exactly the same since the "top-left" marker will flip for the camera space rectangles.
    stacked = stack_images([ann1, ann2])
    assert_images("auto", stacked)


def test_draw_circle_marker():
    coins = load_coins_image()

    ann1 = Annotator(coins)
    ann1.draw_circle_marker(101, 101, 5, label="circle", space="world")
    ann2 = Annotator(coins)
    ann2.draw_circle_marker(1, 1, 5, label="circle", space="camera")

    assert_images(ann1, ann2)
    assert_images("auto", ann1)


def test_draw_crosshairs():
    coins = load_coins_image()

    ann1 = Annotator(coins)
    ann1.draw_crosshairs(101, 101, space="world")
    ann2 = Annotator(coins)
    ann2.draw_crosshairs(1, 1, space="camera")

    assert_images(ann1, ann2)
    assert_images("auto", ann1)


def test_draw_grid():
    coins = load_coins_image()

    ann1 = Annotator(coins)
    ann1.draw_grid(center=Vec2D(100, 100), spacing=10, space="world")
    ann2 = Annotator(coins)
    ann2.draw_grid(center=Vec2D(0, 0), spacing=10, space="camera")

    assert_images(ann1, ann2)
    assert_images("auto", ann1)


def test_draw_arrow_marker():
    coins = load_coins_image()

    ann1 = Annotator(coins)
    ann1.draw_arrow_marker((101, 101), (110, 110), label="arrow", space="world")
    ann2 = Annotator(coins)
    ann2.draw_arrow_marker((1, 1), (10, 10), label="arrow", space="camera")

    assert_images(ann1, ann2)
    assert_images("auto", ann1)


def test_draw_reticle_marker():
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


def test_draw_histogram():
    coins = load_fiducial_img()
    histogram = filters.histogram(coins, bins=64)

    ann = Annotator(coins)
    ann.draw_histogram(histogram)

    ann.save("histogram.png")

    assert_images("auto", ann, 100)
