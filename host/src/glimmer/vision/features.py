# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import cast

import cv2
import numpy as np

from glimmer.common.numpy_ext import Float64x2Array

from .image import VisionImage


def canny_edge(
    image: VisionImage,
    low_threshold=20,
    high_threshold=100,
    aperture_size=3,
) -> VisionImage:
    """Finds edges using the Canny edge detector.

    Args:
    - `low_threshold`: Lower bound for hysteresis thresholding.
    - `high_threshold`: Upper bound for hysteresis thresholding.
    - `aperture_size`: Aperture size for the Sobel operator (OpenCV specific)

    Refs:
    - https://docs.opencv.org/4.x/dd/d1a/group__imgproc__feature.html#ga04723e007ed888ddf11d9ba04e2232de
    - https://scikit-image.org/docs/stable/api/skimage.feature.html#skimage.feature.canny
    """
    image.to_grayscale()

    image.mat = cv2.Canny(
        image.mat,
        threshold1=low_threshold,
        threshold2=high_threshold,
        apertureSize=aperture_size,
    )
    return image


def canny_edge_auto_threshold(
    image: VisionImage,
    threshold_spread: float = 0.33,
    aperture_size=3,
) -> VisionImage:
    """Finds edges using the canny edge detector and attempts to automatically determine a "good" threshold using the
    image's median brightness.

    Refs:
    - http://www.kerrywong.com/2009/05/07/canny-edge-detection-auto-thresholding/
    - https://pyimagesearch.com/2015/04/06/zero-parameter-automatic-canny-edge-detection-with-python-and-opencv/
    """
    image.to_grayscale()

    med = np.median(image.mat)  # type: ignore
    low_threshold = int(max(0, med * (1.0 + threshold_spread)))
    high_threshold = int(min(255, med * (1.0 - threshold_spread)))

    return canny_edge(image, low_threshold=low_threshold, high_threshold=high_threshold, aperture_size=aperture_size)


type CornersArray = Float64x2Array


def corners_shi_tomasi(
    image: VisionImage,
    *,
    quality_level: float = 0.1,
    min_distance: float = 3,
    max_corners: int = 0,
    block_size: int = 3,
) -> CornersArray:
    """Detects strong corners in the image using the Shi-Tomasi method.

    Refs:
    - https://docs.opencv.org/4.x/dd/d1a/group__imgproc__feature.html#ga1d6bb77486c8f92d79c8793ad995d541
    """
    image.to_grayscale()

    corners = cv2.goodFeaturesToTrack(
        image=image.mat,
        maxCorners=max_corners,
        qualityLevel=quality_level,
        minDistance=min_distance,
        blockSize=block_size,
    )

    return _corners_to_array(corners)


def corners_harris(
    image: VisionImage,
    *,
    quality_level: float = 0.1,
    min_distance: float = 3,
    max_corners: int = 0,
    block_size: int = 3,
    k: float = 0.04,
) -> CornersArray:
    """Detects strong corners in the image using the Harris method.

    Refs:
    - https://docs.opencv.org/4.x/dd/d1a/group__imgproc__feature.html#ga1d6bb77486c8f92d79c8793ad995d541
    """
    image.to_grayscale()

    corners = cv2.goodFeaturesToTrack(
        image=image.mat,
        maxCorners=max_corners,
        qualityLevel=quality_level,
        minDistance=min_distance,
        blockSize=block_size,
        k=k,
        useHarrisDetector=True,
    )

    return _corners_to_array(corners)


def corners_subpix(
    image: VisionImage,
    *,
    corners: CornersArray,
    window_size: int = 11,
) -> CornersArray:
    """Refines the position of corners down to subpixel coordinates.

    Refs:
    - https://scikit-image.org/docs/stable/api/skimage.feature.html#skimage.feature.corner_subpix
    """
    corners_ = corners.reshape((1, -1, 2))

    criteria = (
        cv2.TERM_CRITERIA_EPS + cv2.TermCriteria_COUNT,
        40,  # Max count
        0.001,  # Epsilon
    )
    corners_ = cv2.cornerSubPix(
        image=image.mat,
        corners=corners_,
        winSize=(window_size, window_size),
        zeroZone=(-1, -1),
        criteria=criteria,
    )

    return _corners_to_array(corners_)


def _corners_to_array(keypoints: np.ndarray | None) -> CornersArray:
    if keypoints is None:
        return cast(CornersArray, np.array([], dtype=np.float64))

    return cast(CornersArray, keypoints.reshape((-1, 2)))
