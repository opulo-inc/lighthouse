# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import numpy as np

from glimmer.vision.camera_transform import CameraTransform, HomologousValues

from .annotation import Annotator
from .circles import Circle, filter_circles_reject_outliers_by_distance, filter_circles_remove_similar_keep_smallest
from .contours import find_contours
from .features import canny_edge
from .filters import blur_gaussian
from .image import VisionImage

NozzleTipResult = HomologousValues[Circle]


def detect_nozzle(
    img: VisionImage,
    *,
    camera_transform: CameraTransform,
    min_radius: float = 1,
    max_radius: float = 1000,
    min_circularity: float = 0.9,
    blur_ksize: int = 7,
    canny_high_threshold: int = 200,
    circle_filter_position_tolerance: float = 10,
    circle_filter_radius_tolerance: float = 10,
    circle_filter_max_distance: float = 50,
    create_checkpoints: bool = True,
) -> NozzleTipResult | None:
    """Nozzle tip detection using concentric circle analysis.

    Parameters:
    - `blur_ksize` controls the amount of gaussian blur applied before detecting contours. This can reduce the number of
       small contours detected and improve speed, but values above around `17` will break detection altogether. Based
       on testing, `7` appears to be a good all-around choice.
    - `min_circularity` determines how circular candidate contours must be. In testing, `0.92` appears to be a good
      value for this for a variety of nozzles. Lower values start including false circles, higher values, especially
      above `0.95`, end up excluding very small circles which generally harms the overall result.
    - `canny_high_threshold` adjusts the high threshold for canny edge detection, which is used to find contours. This
      technique appears to be robust across a wide range of thresholds, so this shouldn't need to be tweaked. Lower
      thresholds may slow things down as it will yield more contours that have to be filtered.
    - `circle_filter_position_tolerance` controls how similar circles are combined. Below `10` or so, this doesn't have
      a massive impact on accuracy, but it can make performance slightly better by reducing the number of circles to be
      processed. Above `10` or so, accuracy begins to suffer.
    - `circle_filter_radius_tolerance` likewise controls how similar circles are combined, with similar impact.
    - `circle_filter_max_distance` is used to eliminate outliers and in theory generally be set to around the same
       radius as the nozzle. In practice, a value of 50 seems to work well for most cases.
    """

    if create_checkpoints:
        start = img.checkpoint("start")
    else:
        start = img

    # Step 1: Find edges using canny edge

    blur_gaussian(img, ksize=blur_ksize)
    canny_edge(
        img,
        high_threshold=canny_high_threshold,
        low_threshold=int(canny_high_threshold * 0.3),
    )

    if create_checkpoints:
        img.checkpoint("edges")

    # Step 2: Find circular contours

    min_perimeter = _circumference(min_radius)
    max_perimeter = _circumference(max_radius)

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

    circles = filter_circles_remove_similar_keep_smallest(
        circles,
        position_tolerance=circle_filter_position_tolerance,
        radius_tolerance=circle_filter_radius_tolerance,
    )
    circles = filter_circles_reject_outliers_by_distance(circles, max_distance=circle_filter_max_distance)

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
    final_circle = camera_transform.to_mm(final_circle_px)

    if create_checkpoints:
        ann = Annotator(start)
        ann.darken(0.7)
        ann.annotate(final_circle)
        img.checkpoint("result", ann)

    return final_circle


def _circumference(radius: float) -> float:
    return 2 * np.pi * radius
