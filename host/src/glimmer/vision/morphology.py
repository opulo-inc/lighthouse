# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import cv2

from . import VisionImage

type Footprint = cv2.typing.MatLike


def rect(size: int) -> Footprint:
    return cv2.getStructuringElement(cv2.MORPH_RECT, ksize=(size, size))


def ellipse(size: int) -> Footprint:
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, ksize=(size, size))


def cross(size: int) -> Footprint:
    return cv2.getStructuringElement(cv2.MORPH_CROSS, ksize=(size, size))


def opening(image: VisionImage, footprint: Footprint | None = None, iterations=3) -> VisionImage:
    if footprint is None:
        footprint = rect(3)
    return _morph(image=image, op=cv2.MORPH_OPEN, footprint=footprint, iterations=iterations)


def closing(image: VisionImage, footprint: Footprint | None = None, iterations=3) -> VisionImage:
    if footprint is None:
        footprint = rect(3)
    return _morph(image=image, op=cv2.MORPH_CLOSE, footprint=footprint, iterations=iterations)


def erosion(image: VisionImage, footprint: Footprint | None = None, iterations=3) -> VisionImage:
    if footprint is None:
        footprint = rect(3)
    return _morph(image=image, op=cv2.MORPH_ERODE, footprint=footprint, iterations=iterations)


def dialation(image: VisionImage, footprint: Footprint | None = None, iterations=3) -> VisionImage:
    if footprint is None:
        footprint = rect(3)
    return _morph(image=image, op=cv2.MORPH_DILATE, footprint=footprint, iterations=iterations)


def _morph(*, image: VisionImage, op: int, footprint: Footprint, iterations) -> VisionImage:
    cv2.morphologyEx(image.mat, op, footprint, dst=image.mat, iterations=iterations)
    return image
