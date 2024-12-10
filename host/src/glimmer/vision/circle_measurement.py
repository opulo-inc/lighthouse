# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import math
import sys
from copy import copy
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from glimmer.common import canvas2d

from . import ops
from .annotation import ImageAnnotations
from .opencv_image_bitmap import OpenCVImageBitmap


class CircleMeasurement(BaseModel):
    # Coordinates in mm in relative world space, where (0, 0) is the center
    # of the camera's view and y+ is up.
    x: float = 0
    y: float = 0
    diameter: float = 0

    # Coordinates in pixels in image space, where (0, 0) is the top-left corner
    # of the image and y+ is down.
    image_x: float = 0
    image_y: float = 0
    image_diameter: float = 0

    ppmm: float = 1

    @classmethod
    def from_image_space(
        cls,
        *,
        x: float,
        y: float,
        diameter: float,
        width: float,
        height: float,
        ppmm: float,
    ):
        # Converts from pixels to mm, moves the origin from the top-left of the image to the center,
        # ands flip the y-axis.

        cx, cy = width / 2, height / 2

        return cls(
            image_x=x,
            image_y=y,
            image_diameter=diameter,
            x=(x - cx) / ppmm,
            y=(cy - y) / ppmm,
            diameter=diameter / ppmm,
            ppmm=ppmm,
        )

    def distance_from_center(self):
        return math.sqrt(self.x**2 + self.y**2)


def find_circles_with_known_diameter(
    img: canvas2d.IHasImageData,
    *,
    diameter_mm: float,
    ppmm: float,
    margin: float,
    blur: int | None = None,
    sort: Literal["distance_from_center", "diameter_error"] = "distance_from_center",
    **kwargs,
) -> list[CircleMeasurement]:
    img = copy(OpenCVImageBitmap(img))

    diameter_px = diameter_mm * ppmm
    radius_px: float = diameter_px / 2
    min_radius_px = radius_px * (1.0 - margin)
    max_radius_px = radius_px * (1.0 + margin)

    # Guess the blur factor based on the diameter of the circle. So far it appears that a factor of 25% of the diameter
    # works well.
    if blur is None:
        blur = max(7, int(diameter_px * 0.25) | 1)

    px_circles = ops.detect_circles(
        img,
        min_radius=min_radius_px,
        max_radius=max_radius_px,
        blur=blur,
        **kwargs,
    )

    measured_circles = [
        CircleMeasurement.from_image_space(
            x=x,
            y=y,
            diameter=r * 2,
            width=img.width,
            height=img.height,
            ppmm=ppmm,
        )
        for (x, y, r) in px_circles
    ]

    match sort:
        # Sort circles based on how close they are to the center of the image.
        # Their x,y coords are now relative to the center of the image, so we can use the
        # squared distance of (x, y) as a vector.
        case "distance_from_center":
            measured_circles.sort(key=lambda c: c.distance_from_center())

        # Sort circles by much their diameter differs from the expected diameter.
        case "diameter_error":
            measured_circles.sort(key=lambda c: abs(diameter_mm - c.diameter))

    return measured_circles


def annotate_circles(
    dst: canvas2d.IHasImageData, circles: list[CircleMeasurement], *, draw_camera=False
) -> ImageAnnotations:
    draw = ImageAnnotations(dst)

    if draw_camera and circles:
        ppmm = circles[0].ppmm
        draw.annotate_camera(ppmm, draw_grid=True, draw_crosshairs=True)

    draw.context.font = "20px bold sans-serif"
    draw.context.fill_style = (0, 1, 0)

    for n, circle in enumerate(circles):
        x_mm, y_mm, r_mm = circle.x, circle.y, circle.diameter / 2
        x_px, y_px, r_px = (
            circle.image_x,
            circle.image_y,
            circle.image_diameter / 2,
        )

        draw.draw_circle(x_px, y_px, r_px)
        draw.draw_label(
            f"{n} ⍉{r_mm*2:0.2f}\n({x_mm:0.2f}, {y_mm:0.2f})",
            x_px + r_px,
            y_px + r_px / 2,
        )

    return draw


if __name__ == "__main__":
    if len(sys.argv) > 1:
        filename = Path(sys.argv[1])
    else:
        filename = Path(__file__).parent / "resources/fiducial.webp"

    src = OpenCVImageBitmap.load(filename)

    mmpx = 0.01302083
    ppmm = 1 / mmpx

    circles = find_circles_with_known_diameter(
        src,
        diameter_mm=1.0,
        ppmm=ppmm,
        margin=0.25,
    )

    print(f"Found {len(circles)} circles")

    ann = ImageAnnotations(src)
    ann.annotate_camera(ppmm)
    ann = annotate_circles(ann, circles)
    ann.to_image().save(filename.with_stem(filename.stem + "-annotated"))
