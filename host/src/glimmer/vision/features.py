# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import cv2

from .image import VisionImage


def canny_edge(img: VisionImage, low_threshold=20, high_threshold=100, aperture_size=3) -> VisionImage:
    """Finds edges using the Canny edge detector.

    Args:
    - `low_threshold`: Lower bound for hysteresis thresholding.
    - `high_threshold`: Upper bound for hysteresis thresholding.
    - `aperture_size`: Aperture size for the Sobel operator (OpenCV specific)

    Refs:
    - https://docs.opencv.org/4.x/dd/d1a/group__imgproc__feature.html#ga04723e007ed888ddf11d9ba04e2232de
    - https://scikit-image.org/docs/stable/api/skimage.feature.html#skimage.feature.canny
    """
    img.mat = cv2.Canny(
        img.mat,
        threshold1=low_threshold,
        threshold2=high_threshold,
        apertureSize=aperture_size,
    )
    return img
