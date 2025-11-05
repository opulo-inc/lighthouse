# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from math import floor
from typing import cast

import numpy as np

from glimmer.common import canvas2d
from glimmer.common.canvas2d.helpers import stack_images
from glimmer.common.geometry import Angle, BBox2, CameraPose, OBBox2, Vec2
from glimmer.common.numpy_ext import Float64Array
from glimmer.common.testing import assert_images

from . import filters
from ._test_helpers import load_coins_image, load_fiducial_image
from .annotation import Annotator


def test_draw_camera_pose():
    camera = CameraPose.create_from_known_properties(image_size=(100, 100), pixels_per_mm=10, position=(5, 5))

    img = canvas2d.ImageBitmap.create(100, 100, fill=(1, 1, 1, 1))
    ann = Annotator(img, camera_pose=camera)
    ann.draw_camera_pose()

    assert_images("auto", ann)


def test_draw_camera_scale_ruler():
    img = load_fiducial_image()

    ann = Annotator(img)
    ann.draw_camera_scale_ruler()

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
    ann1.draw_rect_marker(BBox2((90, 90), (110, 110)), label="rect", space="world")

    ann2 = Annotator(coins)
    ann2.draw_rect_marker(BBox2((-10, -10), (10, 10)), label="rect", space="camera")

    assert_images(ann1, ann2)
    assert_images("auto", ann1)


def test_draw_rotated_rect_marker():
    coins = load_coins_image()

    ann1 = Annotator(coins)
    ann1.darken(0.8)
    ann1.draw_rotated_rect_marker(OBBox2((100, 100), (20, 10), 0), label="rect 0", space="world")
    ann1.draw_rotated_rect_marker(OBBox2((100, 100), (20, 10), 45), label="rect 1", space="world")

    ann2 = Annotator(coins)
    ann2.darken(0.8)
    ann2.draw_rotated_rect_marker(OBBox2((0, 0), (20, 10), 0), label="rect 0", space="camera")
    ann2.draw_rotated_rect_marker(OBBox2((0, 0), (20, 10), 45), label="rect 1", space="camera")

    assert_images(ann1, ann2)
    assert_images("auto", ann1)


def test_draw_rotated_rect_marker_transformed():
    # This checks how rotated rectangles handle transformation and reprojection.
    # The first annotator show image space, the second shows camera space using `obb.transform()`, the last shows
    # naive re-projection. The first two should look the same but show different rotations - image space is clockwise,
    # camera space is counterclockwise. The third should appear rotated the wrong direction.
    coins = load_coins_image()

    ann1 = Annotator(coins)
    ann1.darken(0.8)
    ann2 = Annotator(coins)
    ann2.darken(0.8)
    ann3 = Annotator(coins)
    ann3.darken(0.8)

    mat = coins.camera_pose.camera.reverse

    for n, angle in enumerate(cast(Float64Array, np.linspace(-360, +360, num=36))):
        x = 80 + (120 * (n % 6))
        y = 100 + (90 * floor(n / 6))
        obb_image_space = OBBox2((x, y), (80, 40), angle)
        obb_camera_space_transformed = obb_image_space.transform(mat)
        obb_camera_space_reprojected = OBBox2(mat.map_point(x, y), mat.map_vector((80, 40)), angle)
        ann1.draw_rotated_rect_marker(
            obb_image_space, label=f"{obb_image_space.rotation.degrees:.0f} deg", space="image"
        )
        ann2.draw_rotated_rect_marker(
            obb_camera_space_transformed,
            label=f"{obb_camera_space_transformed.rotation.degrees:.0f} deg",
            space="camera",
        )
        ann3.draw_rotated_rect_marker(
            obb_camera_space_reprojected,
            label=f"{obb_camera_space_reprojected.rotation.degrees:.0f} deg",
            space="camera",
        )

    # NOTE: ann1 and ann2 won't exactly the same since the "top-left" marker will flip for the camera space rectangles.
    stacked = stack_images([ann1, ann2, ann3])
    assert_images("auto", stacked, tolerance=50)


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
    ann1.draw_grid(center=Vec2(100, 100), spacing=10, space="world")
    ann2 = Annotator(coins)
    ann2.draw_grid(center=Vec2(0, 0), spacing=10, space="camera")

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


def test_draw_posed_image():
    coins = load_coins_image()
    coins_cropped = coins.copy().crop_xywh(50, 50, 50, 50)

    ann = Annotator(coins)
    ann.draw_posed_image(coins_cropped, blend="multiply", alpha=1)

    assert_images("auto", ann, 100)


def test_draw_posed_image_after_zoom():
    coins = load_coins_image()
    coins_cropped = coins.copy().crop_xywh(50, 50, 50, 50)

    ann = Annotator(coins)
    ann.zoom_px(5, (75, 75))

    m3 = ann.draw_posed_image(coins_cropped, blend="multiply", alpha=1)

    ann.draw_rect(((0, 0), (50, 50)), space=m3, thickness=2)

    assert_images("auto", ann, 100)


def test_draw_histogram():
    coins = load_fiducial_image()
    histogram = filters.histogram(coins, bins=64)

    ann = Annotator(coins)
    ann.draw_histogram(histogram)

    ann.save("histogram.png")

    assert_images("auto", ann, 100)
