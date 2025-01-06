# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import numpy as np

from glimmer.vision.camera_space import CameraSpace, CameraSpaceValues

from .annotation import Annotator
from .circles import Circle, filter_circles_reject_outliers_by_distance, filter_circles_remove_similar_keep_smallest
from .contours import find_contours
from .features import canny_edge
from .filters import blur_gaussian
from .image import VisionImage

NozzleTipResult = CameraSpaceValues[Circle]


def detect_nozzle(
    img: VisionImage,
    camera: CameraSpace,
    *,
    min_radius=1,
    max_radius=1000,
    min_circularity=0.9,
    create_checkpoints: bool = True,
) -> NozzleTipResult | None:
    """Nozzle tip detection using concentric circle analysis."""

    if create_checkpoints:
        start = img.checkpoint("start")
    else:
        start = img

    # Step 1: Find edges using canny edge

    blur_gaussian(img, ksize=5)
    canny_edge(img, low_threshold=100, high_threshold=200)

    if create_checkpoints:
        img.checkpoint("edges")

    # Step 2: Find circular contours

    min_perimeter = 2 * np.pi * min_radius
    max_perimeter = 2 * np.pi * max_radius

    contours = find_contours(
        img,
        min_hull_perimeter=min_perimeter,
        max_hull_perimeter=max_perimeter,
        min_hull_circularity=min_circularity,
    )

    if not contours:
        return None

    if create_checkpoints:
        ann = Annotator(img)
        ann.darken(0.7)
        ann.annotate(contours)
        img.checkpoint("contours", ann)

    # Step 3: Construct circles from contours

    circles = [contour.min_enclosing_circle() for contour in contours]

    if create_checkpoints:
        ann = Annotator(img)
        ann.darken(0.7)
        for n, (x, y, r) in enumerate(circles):
            ann.draw_circle(x, y, r, label=f"{n}", fill_alpha=0)
        img.checkpoint("circles", ann)

    # Step 4: Filter circles, removing similar circles and outliers

    circles = filter_circles_remove_similar_keep_smallest(circles, 1, 1)
    circles = filter_circles_reject_outliers_by_distance(circles, max_distance=40)

    if create_checkpoints:
        ann = Annotator(img)
        ann.darken(0.7)
        for n, (x, y, r) in enumerate(circles):
            ann.draw_circle(x, y, r, label=f"{n}", fill_alpha=0)
        img.checkpoint("filtered circles", ann)

    # Step 5: Choose the nozzle location as the smallest remaining circle, as, at this point, it should be the smallest
    # circle in a series of concentric circles.

    if not circles:
        return None

    final_circle_px = Circle(circles[-1])
    final_circle = camera.to_mm(final_circle_px)

    if create_checkpoints:
        ann = Annotator(start)
        ann.darken(0.7)
        ann.annotate(final_circle)
        img.checkpoint("result", ann)

    return final_circle
