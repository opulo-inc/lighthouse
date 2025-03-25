# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Tools estimating *homographies*."""

from __future__ import annotations

from collections.abc import Sequence

import cv2
import numpy as np

from glimmer.common.geometry import Matrix3, Vec2D

from .spatial_transform import SpatialTransform


def estimate_affine_2d(
    src_points: Sequence[Vec2D],
    dst_points: Sequence[Vec2D],
    name: str | None = None,
) -> SpatialTransform:
    """Estimates an affine transformation matrix between two corellated sets of points.

    Refs:
    - https://docs.opencv.org/3.4/d9/d0c/group__calib3d.html#ga27865b1d26bac9ce91efaee83e94d4dd
    - https://scikit-image.org/docs/stable/api/skimage.transform.html#skimage.transform.estimate_transform
    """
    forward = lowlevel_estimate_affine_2d(src_points=src_points, dst_points=dst_points)
    return SpatialTransform.create(forward=forward, name=name)


def lowlevel_estimate_affine_2d(
    src_points: Sequence[Vec2D],
    dst_points: Sequence[Vec2D],
) -> Matrix3:
    src_points_ = np.array(src_points, dtype=np.float64)
    dst_points_ = np.array(dst_points, dtype=np.float64)

    result_6, _ = cv2.estimateAffine2D(
        from_=src_points_,
        to=dst_points_,
        method=cv2.RANSAC,
        maxIters=2000,
        confidence=0.99,
        refineIters=10,
    )

    result_6 = tuple[float, float, float, float, float, float](result_6.astype(np.float64).flat)

    return Matrix3(result_6)
