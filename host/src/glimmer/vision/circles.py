# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Circle detection and measurement"""

import sys
from copy import copy
from pathlib import Path
from typing import Literal, Self, override

import cv2
from pydantic import BaseModel

from glimmer.common.math import Vec2D

from .annotation import Annotator
from .camera_space import CameraSpace
from .filters import blur_gaussian
from .image import VisionImage

type X_Y_Radius = tuple[float, float, float]


class _BaseCircle(BaseModel):
    location: Vec2D
    diameter: float

    def label(self) -> str:
        return f"⍉{self.diameter:0.2f} {self.unit()}\n({self.location.x:0.2f}, {self.location.y:0.2f}) {self.unit()}"

    def unit(self) -> str:
        return ""

    def image_x_y_r(self) -> X_Y_Radius:
        return self.location.x, self.location.y, self.diameter / 2

    # NOTE: Ideally we'd inherit from IAnnotateable interface, but we can't because both Protocol and BaseModel use
    # metaclass tomfoolery and don't like to be used together.

    def __annotate__(self, annotations: Annotator, *, n: int | None = None, **kwargs):
        x, y, r = self.image_x_y_r()
        label = self.label()

        if n is not None:
            label = f"[{n}]\n{label}"

        annotations.draw_circle(x, y, r, label=label)


class ImageSpaceCircle(_BaseCircle):
    """Represents a circle in image space (pixels)"""

    location: Vec2D
    diameter: float

    @override
    def unit(self) -> str:
        return "px"


class WorldSpaceCircle(_BaseCircle):
    """Represents a circle in world space (mm)"""

    location: Vec2D
    diameter: float
    image_space: ImageSpaceCircle

    @classmethod
    def from_image_space(cls, circle: ImageSpaceCircle, camera: CameraSpace) -> Self:
        return cls(
            location=camera.image_to_world(*circle.location),
            diameter=camera.pixels_to_mm(circle.diameter),
            image_space=circle,
        )

    @override
    def unit(self) -> str:
        return "mm"

    @override
    def image_x_y_r(self) -> X_Y_Radius:
        return self.image_space.image_x_y_r()


def detect_circles(
    img: VisionImage,
    min_dist: float = 50,
    min_radius: float = 30,
    max_radius: float = 100,
    max_results: int = 20,
    # NOTE: These parameter defaults are based on the OpenCV manual's description for HOUGH_GRADIENT_ALT.
    threshold: int = 300,  # Should be around 300 for a well-exposed image.
    circularity: float = 0.92,
    inverse_resolution_ratio: float = 1.5,  # Should be 1.5 unless very small circles need to be detected.
    blur: int = 7,  # Lower values result in inconstantly detecting centers, higher values help with noisy images.
) -> list[X_Y_Radius]:
    """Low-level circle detection using Hough Circle Transform."""
    img = img.to_grayscale()

    if blur > 0:
        blur_gaussian(img, blur)

    min_dist = round(min_dist)
    min_radius = round(min_radius)
    max_radius = round(max_radius)

    # NOTE: HOUGH_GRADIENT_ALT is used as it's significantly better than HOUGH_GRADIENT, to the extent that
    # HOUGH_GRADIENT is basically "broken".
    # See: https://github.com/opencv/opencv/pull/16561

    circles = cv2.HoughCircles(
        img.mat,
        method=cv2.HOUGH_GRADIENT_ALT,
        dp=inverse_resolution_ratio,
        minDist=min_dist,
        param1=threshold,
        param2=circularity,
        minRadius=min_radius,
        maxRadius=max_radius,
    )

    if circles is None:
        return []

    return list(circles[0, :max_results])


def find_circles_with_known_diameter_px(
    img: VisionImage,
    *,
    diameter_px: float,
    margin: float,
    blur: int | None = None,
    sort: Literal["distance_from_center", "diameter_error"] = "distance_from_center",
    **kwargs,
) -> list[ImageSpaceCircle]:
    """Find circles with a known diameter.

    - `diameter_px` is the expected diameter of the circle, in pixels.
    - `margin` allows returning circles slightly different from the expected diameter. It should be between 0 and 1.
       If `diameter_px` is 100 and margin is 0.2, then circles between 90 and 110 will be allowed.
    - `blur` applies a blur to the image before attempting to find circles. For our current method, blurring produces
       significantly better results for circle centers. If not specified, it will derive a blur radius from the
       diameter size using a rule-of-thumb. Set to 0 to disable blurring.
    - `sort` determines the order of the circles returned. By default, this sorts by how far the circle is from the
       center of the image.
    """
    img = copy(img)

    center_px = Vec2D(img.width / 2, img.height / 2)
    radius_px: float = diameter_px / 2
    min_radius_px = radius_px * (1.0 - margin / 2)
    max_radius_px = radius_px * (1.0 + margin / 2)

    # Guess the blur factor based on the diameter of the circle. So far it appears that a factor of 25% of the diameter
    # works well.
    if blur is None:
        blur = max(7, int(diameter_px * 0.25) | 1)

    raw_circles = detect_circles(
        img,
        min_radius=min_radius_px,
        max_radius=max_radius_px,
        blur=blur,
        **kwargs,
    )

    circles = [ImageSpaceCircle(location=Vec2D(x, y), diameter=r * 2) for x, y, r in raw_circles]

    match sort:
        # Sort circles based on how close they are to the center of the image.
        case "distance_from_center":
            circles.sort(key=lambda c: (center_px - c.location).squared_magnitude())

        # Sort circles by much their diameter differs from the expected diameter.
        case "diameter_error":
            circles.sort(key=lambda c: abs(diameter_px - c.diameter))

    return circles


def find_circles_with_known_diameter_mm(
    img: VisionImage,
    camera: CameraSpace,
    *,
    diameter_mm: float,
    margin: float,
    blur: int | None = None,
    sort: Literal["distance_from_center", "diameter_error"] = "distance_from_center",
    **kwargs,
) -> list[WorldSpaceCircle]:
    """Finds circles with a known diameter in world space (mm).

    With the obvious exception of `diameter_mm`, all parameters are the same as for
    `find_circles_with_known_diameter_px`.

    Circles are returned in world space.
    """
    diameter_px = camera.mm_to_pixels(diameter_mm)
    circles = find_circles_with_known_diameter_px(
        img,
        diameter_px=diameter_px,
        margin=margin,
        blur=blur,
        sort=sort,
        **kwargs,
    )
    circles = [WorldSpaceCircle.from_image_space(c, camera) for c in circles]
    return circles


def _main():
    if len(sys.argv) > 1:
        filename = Path(sys.argv[1])
    else:
        filename = Path(__file__).parent / "resources/fiducial.webp"

    src = VisionImage.load(filename)
    camera = CameraSpace.create_from_known_properties(
        image_size=(src.width, src.height),
        pixels_per_mm=76.80001966080503,
    )

    circles = find_circles_with_known_diameter_mm(
        src,
        camera=camera,
        diameter_mm=1.0,
        margin=0.25,
    )

    print(f"Found {len(circles)} circles")

    ann = Annotator(src)
    ann.annotate(camera)
    ann.annotate(circles)
    ann.to_image().save(filename.with_stem(filename.stem + "-annotated"))


if __name__ == "__main__":
    _main()
