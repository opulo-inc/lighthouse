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


def detect_circles(
    img: OpenCVImageBitmap,
    blur: int = 5,
    min_dist: float = 50,
    threshold: int = 300,
    circularity: float = 0.92,
    min_radius: float = 30,
    max_radius: float = 100,
    max_results: int = 20,
) -> list[tuple[float, float, float]]:
    img = img.to_grayscale()

    if blur > 0:
        blur_median(img, blur)

    min_dist = round(min_dist)
    min_radius = round(min_radius)
    max_radius = round(max_radius)

    circles = cv2.HoughCircles(
        img.mat,
        method=cv2.HOUGH_GRADIENT_ALT,
        dp=1,
        minDist=min_dist,
        param1=threshold,
        param2=circularity,
        minRadius=min_radius,
        maxRadius=max_radius,
    )

    if circles is None:
        return []

    return list(circles[0, :max_results])
