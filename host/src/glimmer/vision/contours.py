# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

import cv2
import numpy as np

from glimmer.common.math import Vec2D
from glimmer.vision.annotation import SupportsAnnotate

from .image import VisionImage

type ContourPointsArray = np.ndarray[tuple[int, int], np.dtype[np.integer | np.floating]]


@dataclass(slots=True)
class Contour(SupportsAnnotate):
    points: ContourPointsArray
    arc_length: float
    area: float
    centroid: Vec2D
    hull: ContourPointsArray
    hull_area: float
    hull_perimeter: float
    hull_circularity: float

    def min_enclosing_circle(self):
        (x, y), r = cv2.minEnclosingCircle(self.points.reshape(-1, 1, 2))
        return x, y, r

    @override
    def __annotate__(self, annotator, **kwargs):
        ctx = annotator.context
        ctx.line_width = 3
        ctx.stroke_style = annotator.next_qualitative_color()
        ctx.begin_path()
        ctx.move_to(*self.points[0])
        for p in self.points:
            ctx.line_to(*p)
        ctx.line_to(*self.points[0])
        ctx.stroke()


def lowlevel_find_contours(img: VisionImage):
    """Lowest-level contour finding, returns unfiltered contours.

    Use `find_contours()` instead to reduce the number of contours processed and convert them to `Contour` instances.

    Refs:
    - https://docs.opencv.org/4.x/d3/dc0/group__imgproc__shape.html#gadf1ad6a0b82947fa1fe3c3d497f260e0
    """
    contours, _ = cv2.findContours(
        img.mat,
        cv2.RETR_LIST,
        cv2.CHAIN_APPROX_TC89_KCOS,
    )
    return contours


def find_contours(
    img: VisionImage,
    *,
    min_area: float | None = None,
    max_area: float | None = None,
    min_arc_length: float | None = None,
    max_arc_length: float | None = None,
    use_closed_arc_length: bool = True,
    min_hull_area: float | None = None,
    max_hull_area: float | None = None,
    min_hull_perimeter: float | None = None,
    max_hull_perimeter: float | None = None,
    min_hull_circularity: float | None = None,
) -> list[Contour]:
    results = []

    raw_contours = lowlevel_find_contours(img)

    for contour in raw_contours:
        # Convex hull checks are generally faster, so do those first.
        hull = cv2.convexHull(contour)

        hull_area = cv2.contourArea(hull)
        if min_hull_area is not None and hull_area < min_hull_area:
            continue
        if max_hull_area is not None and hull_area > max_hull_area:
            continue

        hull_perimeter = cv2.arcLength(hull, closed=True)
        if min_hull_perimeter is not None and hull_perimeter < min_hull_perimeter:
            continue
        if max_hull_perimeter is not None and hull_perimeter > max_hull_perimeter:
            continue

        if min_hull_circularity is not None:
            # NOTE: OpenCV's normal arcLength and contourArea calculations give basically useless results for
            # calculating circularity, so instead, this filters based on the circularity of the _convex hull_. This can
            # lead to false positives, but it's a decent enough first-pass. Further filtering can be done with
            # circle/ellipse fitting algorithms if needed.
            hull = cv2.convexHull(contour)
            hull_area = cv2.contourArea(hull)
            hull_perimeter = cv2.arcLength(hull, closed=True)

            if hull_perimeter == 0:
                continue

            hull_circularity = (4 * np.pi * hull_area) / (hull_perimeter**2)
            if hull_circularity < min_hull_circularity:
                continue
        else:
            hull_circularity = -1

        # Contour checks
        moments = cv2.moments(contour)
        contour_area = moments["m00"]

        if min_area is not None and contour_area < min_area:
            continue
        if max_area is not None and contour_area > max_area:
            continue

        try:
            centroid = Vec2D(moments["m10"] / moments["m00"], moments["m01"] / moments["m00"])
        except ZeroDivisionError:
            # Some contours cause a divide by zero here, so just mark their centroid as outside the image space.
            centroid = Vec2D(-1, -1)

        arc_length = cv2.arcLength(contour, closed=use_closed_arc_length)

        if arc_length <= 0:
            # Degenerate contours can return negative arc lengths.
            continue
        if min_arc_length is not None and arc_length < min_arc_length:
            continue
        if max_arc_length is not None and arc_length > max_arc_length:
            continue

        results.append(
            Contour(
                points=contour.reshape(-1, 2),
                area=contour_area,
                arc_length=arc_length,
                centroid=centroid,
                hull=hull.reshape(-1, 2),
                hull_area=hull_area,
                hull_perimeter=hull_perimeter,
                hull_circularity=hull_circularity,
            )
        )

    return results
