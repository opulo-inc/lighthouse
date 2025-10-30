# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""OpenCV-based implementations for specific geometric algorithms."""

from __future__ import annotations

from typing import cast

import cv2
import numpy as np


def estimate_similarity_transformation(
    src_points: np.ndarray,
    dst_points: np.ndarray,
) -> np.ndarray:
    result_6, _ = cv2.estimateAffinePartial2D(
        from_=src_points,
        to=dst_points,
        method=cv2.RANSAC,
        maxIters=2000,
        confidence=0.99,
        refineIters=10,
    )

    return result_6.astype(np.float64)


def estimate_affine_transformation(
    src_points: np.ndarray,
    dst_points: np.ndarray,
) -> np.ndarray:
    result_6, _ = cv2.estimateAffine2D(
        from_=src_points,
        to=dst_points,
        method=cv2.RANSAC,
        maxIters=2000,
        confidence=0.99,
        refineIters=10,
    )

    return result_6.astype(np.float64)


def minimum_oriented_envelope(
    points: np.ndarray,
) -> None | tuple[tuple[float, float], tuple[float, float], float]:
    if len(points) < 3:
        return None

    # OpenCV requires 32-bit floats for minAreaRect. It's nasty.
    points = points.astype(np.float32)

    center, size, rotation = cv2.minAreaRect(points)

    if size == (0, 0):
        return None

    return (
        cast(tuple[float, float], center),
        cast(tuple[float, float], size),
        rotation,
    )
