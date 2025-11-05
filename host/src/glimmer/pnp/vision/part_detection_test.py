# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Literal

import pytest

from glimmer.common import canvas2d
from glimmer.common.geometry.camera_pose import CameraPose
from glimmer.pnp.vision.part_detection import detect_part
from glimmer.vision.image import VisionImage


def generate_image(*, w: int = 620, h: int = 620, rotation: float = 0) -> VisionImage:
    s = 100

    canvas = canvas2d.Canvas(w, h)
    ctx = canvas.get_context()

    ctx.fill_style = "#000"
    ctx.fill_rect(0, 0, w, h)

    ctx.translate(w / 2, h / 2)
    ctx.rotate_degrees(rotation)
    ctx.fill_style = "#FFF"
    ctx.fill_rect(-s / 2, -s / 2, s, s)

    camera = CameraPose.create_from_known_properties(
        image_size=(w, h),
        position=(0, 0),
        pixels_per_mm=100,
    )
    image = VisionImage(canvas, camera_pose=camera)

    return image


@pytest.mark.parametrize(
    "strategy",
    ["contour", "corner"],
)
@pytest.mark.parametrize(
    "crop",
    [True, False],
)
@pytest.mark.parametrize(
    "rotation",
    [0, 45],
)
def test_part_detection_simple(
    strategy: Literal["contour", "corner"],
    crop: bool,  # noqa: FBT001
    rotation: float,
    save_debug_image_name,
):
    # Tests against a synthetic square rendered dead center in an image.

    image = generate_image(rotation=rotation)

    result = detect_part(
        image.copy(),
        part_diameter_mm=1,
        strategy=strategy,
        crop=crop,
    )
    if save_debug_image_name:
        result.save_chart(save_debug_image_name)

    one_pixel_in_mm = image.camera_pose.px_to_mm(1)

    center_tolerance = 0.0001  # mm

    # Due to the use of canny edge, synthetic images like this can appear larger or offset by about ~0.5px, so
    # we account for that with this factor
    center_tolerance += one_pixel_in_mm / 2

    size_tolerance = 0.02  # mm

    # When detecting the rotated square, antialiasing can cause thresholding to make the object appear slightly larger
    # or smaller, so this accounts for that.
    if rotation != 0:
        size_tolerance += one_pixel_in_mm / 2

    obb = result.obb.camera
    assert obb.center.is_close((0, 0), rel=center_tolerance, abs=center_tolerance)
    assert obb.size.is_close((1, 1), rel=size_tolerance, abs=size_tolerance)

    # Note that canny edge artifacts should *not* impact rotation
    assert abs(obb.rotation.degrees) == pytest.approx(rotation)
