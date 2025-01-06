# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import cv2
import numpy as np

from .image import VisionImage


def canny_edge(
    img: VisionImage,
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
    img.to_grayscale()

    img.mat = cv2.Canny(
        img.mat,
        threshold1=low_threshold,
        threshold2=high_threshold,
        apertureSize=aperture_size,
    )
    return img


def canny_edge_auto_threshold(
    img: VisionImage,
    threshold_spread: float = 0.33,
    aperture_size=3,
) -> VisionImage:
    """Finds edges using the canny edge detector and attempts to automatically determine a "good" threshold using the
    image's median brightness.

    Refs:
    - http://www.kerrywong.com/2009/05/07/canny-edge-detection-auto-thresholding/
    - https://pyimagesearch.com/2015/04/06/zero-parameter-automatic-canny-edge-detection-with-python-and-opencv/
    """
    img.to_grayscale()

    med = np.median(img.mat)  # type: ignore
    low_threshold = int(max(0, med * (1.0 + threshold_spread)))
    high_threshold = int(min(255, med * (1.0 - threshold_spread)))

    return canny_edge(img, low_threshold=low_threshold, high_threshold=high_threshold, aperture_size=aperture_size)
