# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helpers for analyzing images via OpenCV."""

import cv2

from .opencv_image_bitmap import OpenCVImageBitmap


def blur_median(img: OpenCVImageBitmap, ksize: int) -> OpenCVImageBitmap:
    ksize = ksize | 1  # Ensure ksize is an odd integer
    cv2.medianBlur(src=img.mat, ksize=ksize, dst=img.mat)
    return img


def blur_gaussian(img: OpenCVImageBitmap, ksize: int, sigma: float = 0):
    ksize = ksize | 1  # Ensure ksize is an odd integer
    cv2.GaussianBlur(src=img.mat, ksize=(ksize, ksize), sigmaX=sigma, sigmaY=sigma, dst=img.mat)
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
