# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Tools for estimating and working with *homographies*, transformations between coordinate spaces"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from . import _opencv
from .matrix3 import Matrix3
from .vec2 import Vec2Like


def estimate_similarity_transform(
    src_points: Sequence[Vec2Like] | np.ndarray,
    dst_points: Sequence[Vec2Like] | np.ndarray,
) -> Matrix3:
    """Estimates a similarity transformation matrix between two corellated sets of points.

    Similarity transformations are limited to scaling, rotation, and translation.

    NOTE: This can not handle mirroring/flipping

    Refs:
    - https://docs.opencv.org/4.12.0/d9/d0c/group__calib3d.html#gad767faff73e9cbd8b9d92b955b50062d
    - https://scikit-image.org/docs/stable/api/skimage.transform.html#skimage.transform.estimate_transform
    """
    src_points_ = np.array(src_points, dtype=np.float64)
    dst_points_ = np.array(dst_points, dtype=np.float64)
    affine = _opencv.estimate_similarity_transformation(src_points_, dst_points_)
    forward = Matrix3(affine)
    return forward


def estimate_affine_transform(
    src_points: Sequence[Vec2Like] | np.ndarray,
    dst_points: Sequence[Vec2Like] | np.ndarray,
) -> Matrix3:
    """Estimates an affine transformation matrix between two corellated sets of points.

    Affine transformations are limited to scaling, rotation, translation, and skew.

    Refs:
    - https://docs.opencv.org/4.12.0/d9/d0c/group__calib3d.html#gad767faff73e9cbd8b9d92b955b50062d
    - https://scikit-image.org/docs/stable/api/skimage.transform.html#skimage.transform.estimate_transform
    """
    src_points_ = np.array(src_points, dtype=np.float64)
    dst_points_ = np.array(dst_points, dtype=np.float64)
    affine = _opencv.estimate_affine_transformation(src_points_, dst_points_)
    forward = Matrix3(affine)
    return forward
