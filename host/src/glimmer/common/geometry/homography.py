# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Tools estimating *homographies*."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from . import _opencv
from .matrix3 import Matrix3
from .vec2d import Vec2DLike


def estimate_affine_2d(
    src_points: Sequence[Vec2DLike] | np.ndarray,
    dst_points: Sequence[Vec2DLike] | np.ndarray,
) -> Matrix3:
    """Estimates an affine transformation matrix between two corellated sets of points.

    Refs:
    - https://docs.opencv.org/3.4/d9/d0c/group__calib3d.html#ga27865b1d26bac9ce91efaee83e94d4dd
    - https://scikit-image.org/docs/stable/api/skimage.transform.html#skimage.transform.estimate_transform
    """
    src_points_ = np.array(src_points, dtype=np.float64)
    dst_points_ = np.array(dst_points, dtype=np.float64)
    affine = _opencv.estimate_affine_2d(src_points_, dst_points_)
    forward = Matrix3(affine)
    return forward
