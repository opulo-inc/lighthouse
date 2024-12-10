# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helpers for analyzing images via OpenCV."""

import cv2
import cv2.ximgproc
import numpy as np

from .opencv_image_bitmap import OpenCVImageBitmap


def blur_median(img: OpenCVImageBitmap, ksize: int) -> OpenCVImageBitmap:
    ksize |= 1  # Ensure ksize is an odd integer
    cv2.medianBlur(src=img.mat, ksize=ksize, dst=img.mat)
    return img


def blur_gaussian(img: OpenCVImageBitmap, ksize: int, sigma: float = 0) -> OpenCVImageBitmap:
    ksize |= 1  # Ensure ksize is an odd integer
    cv2.GaussianBlur(src=img.mat, ksize=(ksize, ksize), sigmaX=sigma, sigmaY=sigma, dst=img.mat)
    return img


def threshold_sauvola(img: OpenCVImageBitmap, window_size: int = 15, k: float = 0.2, r: int = 127) -> OpenCVImageBitmap:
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


type Circle = tuple[float, float, float]


def detect_circles(
    img: OpenCVImageBitmap,
    min_dist: float = 50,
    min_radius: float = 30,
    max_radius: float = 100,
    max_results: int = 20,
    # NOTE: These parameter defaults are based on the OpenCV manual's description for HOUGH_GRADIENT_ALT.
    threshold: int = 300,  # Should be around 300 for a well-exposed image.
    circularity: float = 0.92,
    inverse_resolution_ratio: float = 1.5,  # Should be 1.5 unless very small circles need to be detected.
    blur: int = 7,  # Lower values result in inconsistly detecting centers, higher values help with noisy images.
) -> list[Circle]:
    img = img.to_grayscale()

    if blur > 0:
        blur_gaussian(img, blur)

    min_dist = round(min_dist)
    min_radius = round(min_radius)
    max_radius = round(max_radius)

    # NOTE: HOUGH_GRADIENT_ALT is used as it's significantly better than HOUGH_GRADIENT, to the exent that
    # HOUGH_GRADIENT is basically "broken".
    # See: https://github.com/opencv/opencv/pull/16561

    circles = cv2.HoughCircles(
        img.mat,
        method=cv2.HOUGH_GRADIENT_ALT,
        dp=inverse_resolution_ratio,
        minDist=min_dist,
        param1=threshold,
        param2=circularity,
        minRadius=min_radius,
        maxRadius=max_radius,
    )

    if circles is None:
        return []

    return list(circles[0, :max_results])
