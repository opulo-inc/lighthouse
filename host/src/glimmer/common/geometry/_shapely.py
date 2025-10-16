# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Shapely-based implementations for specific geometric algorithms."""

import warnings

import numpy as np
import shapely

# Silence spurious warnings from oriented_envelope.
# See: https://github.com/shapely/shapely/issues/2215
warnings.filterwarnings(
    action="ignore",
    category=RuntimeWarning,
    module="shapely",
    message=r"divide by zero encountered in oriented_envelope",
)
warnings.filterwarnings(
    action="ignore",
    category=RuntimeWarning,
    module="shapely",
    message=r"invalid value encountered in oriented_envelope",
)


def minimum_oriented_envelope(
    points: np.ndarray,
) -> None | tuple[tuple[float, ...], tuple[float, ...], tuple[float, ...], tuple[float, ...]]:
    if len(points) < 3:
        return None

    multipoints = shapely.MultiPoint(points)
    poly = shapely.oriented_envelope(multipoints)

    if not isinstance(poly, shapely.Polygon):
        return None

    p0, p1, p2, p3 = poly.exterior.coords[:4]

    return p0, p1, p2, p3


def polygon_intersection_area(a, b) -> float:
    p1 = shapely.Polygon(a)
    p2 = shapely.Polygon(b)
    overlap = shapely.intersection(p1, p2)

    if shapely.is_empty(overlap):
        return 0

    return shapely.area(overlap)
