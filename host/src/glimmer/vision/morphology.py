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


def opening(image: VisionImage, footprint: Footprint | None = None, iterations=1) -> VisionImage:
    """Performs morphological opening on the given image.

    NOTE: The `iterations` parameter might be counter-intuitive, since morphological opening is (typically) idempotent.
          `iterations` doesn't cause *opening* to be applied multiple times, but instead causes the individual erode
          and dialate operations to be done multiple times- 2 iterations is `erode -> erode -> dialate -> dialate` not
          `erode -> dialate -> erode -> dialate`.

    Ref:
    - https://docs.opencv.org/4.11.0/d4/d86/group__imgproc__filter.html#ga67493776e3ad1a3df63883829375201f
    """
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
