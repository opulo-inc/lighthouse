# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import numpy as np

from glimmer.common.geometry import TupleXYR

from .annotation import Annotator
from .circles import (
    filter_circles_remove_similar_keep_smallest,
    group_nested_circles,
    sort_circles_largest_first,
)
from .contours import find_contours
from .features import canny_edge
from .filters import blur_gaussian
from .image import VisionImage

# TODO: find_nested_circles should return a dataclass with additional information, and it should absorb the
# annotation code within find_nested_circles.
NestedCircleGroups = list[list[TupleXYR]]


def find_nested_circles(
    image: VisionImage,
    *,
    min_radius: float = 1,
    max_radius: float = 1000,
    min_circularity: float = 0.9,
    blur_ksize: int = 7,
    canny_high_threshold: int = 200,
    circle_filter_position_tolerance: float = 10,
    circle_filter_radius_tolerance: float = 10,
    grouping_radial_tolerance_factor: float = 1.01,
    create_annotations: bool = True,
) -> NestedCircleGroups | None:
    """Find nested circles within an image.

    Parameters:
    - `blur_ksize` controls the amount of gaussian blur applied before detecting contours. This can reduce the number of
       small contours detected and improve speed, but values above around `17` will break detection altogether. Based
       on testing, `7` appears to be a good all-around choice.
    - `min_circularity` determines how circular candidate contours must be. In testing, `0.92` appears to be a good
      value for real-world images. Lower values start including false circles, higher values, especially above `0.95`,
      end up excluding very small circles which generally harms the overall result.
    - `canny_high_threshold` adjusts the high threshold for canny edge detection, which is used to find contours. This
      technique appears to be robust across a wide range of thresholds, so this shouldn't need to be tweaked. Lower
      thresholds may slow things down as it will yield more contours that have to be filtered.
    - `circle_filter_position_tolerance` controls how similar circles are combined. Below `10` or so, this doesn't have
      a massive impact on accuracy, but it can make performance slightly better by reducing the number of circles to be
      processed. Above `10` or so, accuracy begins to suffer.
    - `circle_filter_radius_tolerance` likewise controls how similar circles are combined, with similar impact.
    - `grouping_radial_tolerance_factor` values above 1 allow nearly-nested circles to be grouped together, values below
      1 will require circles to be nested with some margin to be grouped together.

    Returns:
        A list of circle groups. Each group is a list of nested circles ordered largest to smallest.
    """
    image.timeline.start()

    if create_annotations:
        annotator_src = Annotator(image)
        annotator_src.darken(0.7)
    else:
        annotator_src = image

    # Step 1: Find edges using canny edge

    blur_gaussian(image, ksize=blur_ksize)
    canny_edge(
        image,
        high_threshold=canny_high_threshold,
        low_threshold=int(canny_high_threshold * 0.3),
    )

    image.timeline.add(label="edges")

    # Step 2: Find circular contours

    min_perimeter = _circumference(min_radius)
    max_perimeter = _circumference(max_radius)

    contours = find_contours(
        image,
        min_hull_perimeter=min_perimeter,
        max_hull_perimeter=max_perimeter,
        min_hull_circularity=min_circularity,
    )

    if not contours:
        return None

    if create_annotations:
        ann = Annotator(annotator_src)
        ann.darken(0.7)
        ann.draw_polylines(contours, closed=True)
        image.timeline.add(annotation=ann, label="contours")

    # Step 3: Construct circles from contours

    circles = [contour.min_enclosing_circle() for contour in contours]
    circles = sort_circles_largest_first(circles)

    if create_annotations:
        ann = Annotator(annotator_src)
        for n, (x, y, r) in enumerate(circles):
            ann.draw_circle_marker(x, y, r, label=f"{n}", fill_alpha=0)
        image.timeline.add(annotation=ann, label="unfiltered circles")

    # Step 4: Filter circles, removing similar circles and outliers

    circles = filter_circles_remove_similar_keep_smallest(
        circles,
        position_tolerance=circle_filter_position_tolerance,
        radius_tolerance=circle_filter_radius_tolerance,
    )

    if create_annotations:
        ann = Annotator(annotator_src)
        for n, (x, y, r) in enumerate(circles):
            ann.draw_circle_marker(x, y, r, label=f"{n}", fill_alpha=0)
        image.timeline.add(annotation=ann, label="filtered circles")

    # Step 5: Group circles

    circle_groups = group_nested_circles(
        circles,
        radial_tolerance_factor=grouping_radial_tolerance_factor,
    )

    if create_annotations:
        ann = Annotator(annotator_src)
        for n, group in enumerate(circle_groups):
            color = ann.next_qualitative_color()
            for m, (x, y, r) in enumerate(group):
                ann.draw_circle_marker(x, y, r, label=f"{n}:{m}", fill_alpha=0, color=color)
        image.timeline.add(annotation=ann, label="grouped circles")

    return circle_groups


def _circumference(radius: float) -> float:
    return 2 * np.pi * radius
