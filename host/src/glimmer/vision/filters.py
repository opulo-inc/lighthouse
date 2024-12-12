# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Filters (blur, threshold, etc.)"""

import cv2
import cv2.ximgproc
import numpy as np

from .image import VisionImage


def blur_median(img: VisionImage, ksize: int) -> VisionImage:
    ksize |= 1  # Ensure ksize is an odd integer
    cv2.medianBlur(src=img.mat, ksize=ksize, dst=img.mat)
    return img


def blur_gaussian(img: VisionImage, ksize: int, sigma: float = 0) -> VisionImage:
    ksize |= 1  # Ensure ksize is an odd integer
    cv2.GaussianBlur(src=img.mat, ksize=(ksize, ksize), sigmaX=sigma, sigmaY=sigma, dst=img.mat)
    return img


def threshold_sauvola(img: VisionImage, window_size: int = 15, k: float = 0.2, r: int = 127) -> VisionImage:
    """Local thresholding using Sauvola's technique, great for thresholding images such as black text on white paper.

    - `window_size` determines how many pixels around a given pixel are included in its thresholding calculation.
       higher values tend towards global thresholding, while lower values produce more local thresholding.
    - `k` is the weight of standard deviation. It should be between 0 and 1, lower values reduce the influence of
       neighboring pixels while higher values increase it.
    - `r` is an optional parameter specifying the maximum standard deviation.

    Refs:
    - https://docs.opencv.org/4.10.0/df/d2d/group__ximgproc.html#gab042a5032bbb85275f1fd3e04e7c7660
    - https://scikit-image.org/docs/0.24.x/api/skimage.filters.html#skimage.filters.threshold_sauvola
    """
    window_size |= 1

    img = img.to_grayscale()

    thresh = cv2.ximgproc.niBlackThreshold(
        img.mat,
        maxValue=1.0,
        type=cv2.THRESH_BINARY,
        blockSize=window_size | 1,
        k=k,
        binarizationMethod=cv2.ximgproc.BINARIZATION_SAUVOLA,
        r=r,
    )
    img.mat = thresh.astype(np.uint8) * np.uint8(255)

    return img
