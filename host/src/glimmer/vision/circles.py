# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Circle detection and measurement"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from typing import Literal, Self, override

import cv2
import numpy as np

from glimmer.common.math import Vec2D
from glimmer.common.math.matrix3 import Matrix3

from .annotation import Annotator, SupportsAnnotate
from .camera_pose import CameraPosedValue, SupportsCameraPoseTransform
from .filters import blur_gaussian
from .image import VisionImage

type CircleXYR = tuple[float, float, float]


class Circle(SupportsAnnotate, SupportsCameraPoseTransform, tuple[float, float, float]):
    """Wrapper over bare (x, y, radius) circles with some helpful utilities."""

    __slots__ = ()

    @classmethod
    def from_iterable(cls, values: Iterable[CircleXYR]) -> list[Self]:
        return [cls(c) for c in values]

    @property
    def x(self) -> float:
        return self[0]

    @property
    def y(self) -> float:
        return self[1]

    @property
    def r(self) -> float:
        return self[2]

    @property
    def xy(self) -> Vec2D:
        return Vec2D(*self[:2])

    @property
    def d(self) -> float:
        return self.r * 2

    @property
    def label(self) -> str:
        return f"({self.x:0.2f}, {self.y:0.2f})\n⍉ {self.d:0.2f}"

    @override
    def transform(self, matrix: Matrix3):
        """Returns a copy of this circle transformed by the given matrix.

        NOTE: This isn't strictly mathematically correct, since `Matrix3` can encode affine/projective transformations,
        which would result in the circle becoming a ellipse. This isn't a concern for our purposes, though.
        """
        x, y = matrix.map_point(self.x, self.y)
        r = matrix.map_radius(self.r)
        return self.__class__((x, y, r))

    @override
    def __annotate__(
        self,
        annotations: Annotator,
        *,
        n: int | None = None,
        **kwargs,
    ):
        x, y, r = self

        if n is not None:
            label = f"{n}\n{self.label}"
        else:
            label = self.label

        annotations.draw_circle(x, y, r, label=label)


class CameraPosedCircle(CameraPosedValue[Circle]):
    """Represents homologous circles across world, camera, and image space."""

    @override
    def __annotate__(
        self,
        ann: Annotator,
        *,
        n: int | None = None,
        **kwargs,
    ):
        x, y, r = self.image

        label = f"{self.camera.label} mm"
        if n is not None:
            label = f"[{n}]\n{label}"

        ann.draw_circle(x, y, r, label=label)


def lowlevel_detect_circles_via_hough(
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
) -> Sequence[CircleXYR]:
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


def find_circles_with_known_diameter(
    img: VisionImage,
    *,
    diameter: float,
    margin: float,
    blur: int | None = None,
    sort: Literal["distance_from_center", "diameter_error"] = "distance_from_center",
    **kwargs,
) -> list[Circle]:
    """Find circles with a known diameter.

    - `diameter` is the expected diameter of the circle, in pixels.
    - `margin` allows returning circles slightly different from the expected diameter. It should be between 0 and 1.
       If `diameter_px` is 100 and margin is 0.2, then circles between 90 and 110 will be allowed.
    - `blur` applies a blur to the image before attempting to find circles. For our current method, blurring produces
       significantly better results for circle centers. If not specified, it will derive a blur radius from the
       diameter size using a rule-of-thumb. Set to 0 to disable blurring.
    - `sort` determines the order of the circles returned. By default, this sorts by how far the circle is from the
       center of the image.
    """
    center_px = Vec2D(img.width / 2, img.height / 2)
    radius_px: float = diameter / 2
    min_radius_px = radius_px * (1.0 - margin / 2)
    max_radius_px = radius_px * (1.0 + margin / 2)

    # Guess the blur factor based on the diameter of the circle. So far it appears that a factor of 25% of the diameter
    # works well.
    if blur is None:
        blur = max(7, int(diameter * 0.25) | 1)

    raw_circles = lowlevel_detect_circles_via_hough(
        img,
        min_radius=min_radius_px,
        max_radius=max_radius_px,
        blur=blur,
        **kwargs,
    )

    circles = Circle.from_iterable(raw_circles)

    match sort:
        # Sort circles based on how close they are to the center of the image.
        case "distance_from_center":
            circles.sort(key=lambda c: (center_px - c.xy).squared_magnitude())

        # Sort circles by much their diameter differs from the expected diameter.
        case "diameter_error":
            circles.sort(key=lambda c: abs(diameter - c.d))

    return circles


def filter_circles_remove_similar_keep_smallest(
    circles: Sequence[CircleXYR],
    position_tolerance: float = 1,
    radius_tolerance: float = 1,
) -> Sequence[CircleXYR]:
    """Filters circles by removing similar circles and keeping the smallest of two similar circles.

    Similarity is determined by the `position_tolerance` and `radius_tolerance`.
    """
    if not circles:
        return []

    circles = sort_circles_largest_first(circles)

    out = []
    for n, (x, y, r) in enumerate(circles):
        # if there's a circle in a similar position with a slightly smaller size, then skip this one.
        for x_, y_, r_ in circles[n + 1 :]:
            r_diff = abs(r - r_)
            pos_diff = abs(x - x_) + abs(y - y_)
            if r_diff < radius_tolerance and pos_diff < position_tolerance:
                break
        else:
            out.append((x, y, r))
    return out


def filter_circles_reject_outliers_by_distance(
    circles: Sequence[CircleXYR],
    max_distance: float,
    std: float = 1,
) -> Sequence[CircleXYR]:
    """Filters circles by rejecting circles that are too distant from the average location of all circles."""
    # TODO: this will reject cromulent circles if there are no *real* outliers, so the max_distance argument is designed to
    # work around that. A more robust method would reject outliers by grouping circles into clusters based on location
    # and removing distant groups.

    if not circles:
        return []

    circles_xy = np.array(circles)[..., :2]
    mx, my = np.median(circles_xy, axis=0)
    stdx, stdy = np.std(circles_xy, axis=0, mean=(mx, my))
    stdx *= std
    stdy *= std

    if stdx < max_distance and stdy < max_distance:
        return circles

    out = []
    for x, y, r in circles:
        dx = abs(x - mx)
        dy = abs(y - my)
        if dx > stdx or dy > stdy:
            continue
        out.append((x, y, r))
    return out


def group_circles_by_overlap(circles: Sequence[CircleXYR]) -> list[list[CircleXYR]]:
    if not circles:
        return []

    circles = sort_circles_largest_first(circles)
    groups: dict[CircleXYR, list[CircleXYR]] = {}

    for c in circles:
        for group_c, group in groups.items():
            if check_circle_contains_circle(group_c, c):
                group.append(c)
                break
        else:
            groups[c] = [c]

    return list(groups.values())


def sort_circles_largest_first(circles: Sequence[CircleXYR]) -> list[CircleXYR]:
    return sorted(circles, key=lambda c: c[2], reverse=True)


def check_circle_contains_circle(larger: CircleXYR, smaller: CircleXYR):
    x1, y1, r1 = larger
    x2, y2, r2 = smaller

    dist = math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)

    return r1 > dist + r2
