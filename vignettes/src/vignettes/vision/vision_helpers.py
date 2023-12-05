# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helpers for interacting with OpenCV"""

import cv2
import numpy as np
from cv2.typing import MatLike


def to_grayscale(mat: MatLike):
    """Converts a BGR color image to grayscale"""
    return cv2.cvtColor(src=mat, code=cv2.COLOR_BGR2GRAY)


def mask_circle(mat: MatLike, *, radius: int):
    """Masks a given image with a centered circle"""
    h, w = mat.shape[:2]
    center = [w // 2, h // 2]
    mask = np.zeros([h, w], dtype="uint8")
    cv2.circle(mask, center=center, radius=radius, color=(255,), thickness=cv2.FILLED)
    return cv2.bitwise_and(mat, mat, mask=mask)


def blur(mat: MatLike, *, factor: int):
    """Applies gaussian blur to the given image"""
    cv2.blur(
        src=mat,
        ksize=[factor, factor],
        dst=mat,
    )
    return mat


def threshold(mat: MatLike, *, min=127):  # noqa: A002
    """Applies standard thresholding to given image"""
    cv2.threshold(
        src=mat,
        dst=mat,
        thresh=min,
        maxval=255,
        type=cv2.THRESH_BINARY,
    )
    return mat


def contours(mat: MatLike):
    """Finds simple, external contours in a given image"""
    contours, _ = cv2.findContours(mat, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    return contours


def filter_contours_by_area(contours, *, min, max):  # noqa: A002
    """Filters contours based on their area (px^2)"""
    for con in contours:
        area = abs(cv2.contourArea(con, oriented=True))
        if min < area < max:
            yield con


def combine_contours(contours):
    """Combines all given contours into a single contour."""
    while len(contours) > 1:
        contours[0] = np.concatenate((contours[0], contours[1]), axis=0)
        del contours[1]
    return contours[0]


def draw_crosshairs(out: MatLike, color=(0, 0, 0), size=10):
    """Draws crosshairs in the center of the image."""
    h, w = out.shape[:2]
    center = np.intp((w // 2, h // 2))  # type: ignore
    cv2.line(
        out,
        pt1=center - [size, 0],  # type: ignore
        pt2=center + [size, 0],  # type: ignore  # noqa: RUF005
        color=color,
        thickness=1,
    )  # type: ignore
    cv2.line(
        out,
        pt1=center - [0, size],  # type: ignore
        pt2=center + [0, size],  # type: ignore  # noqa: RUF005
        color=color,
        thickness=1,
    )  # type: ignore


def draw_oriented_bounding_box(out: MatLike, rect):
    """Draw the given oriented bounding box, showing its center and rotation axis"""
    center = rect[0]
    angle = rect[2]

    rect_pts = cv2.boxPoints(rect)
    cv2.drawContours(
        out,
        contours=[np.intp(rect_pts)],  # type:ignore
        contourIdx=0,
        color=(255, 255, 0),
        thickness=2,
        lineType=cv2.LINE_AA,
    )  # type: ignore

    edge = rotate((200, 0), 0)
    edge = [center[0] + edge[0], center[1] + edge[1]]
    cv2.line(
        out,
        pt1=np.intp(center),  # type: ignore
        pt2=np.intp(edge),  # type: ignore
        color=(255, 0, 0),
        thickness=1,
        lineType=cv2.LINE_AA,
    )  # type: ignore

    edge = rotate((200, 0), angle)
    edge = [center[0] + edge[0], center[1] + edge[1]]
    cv2.line(
        out,
        pt1=np.intp(center),  # type: ignore
        pt2=np.intp(edge),  # type: ignore
        color=(255, 100, 100),
        thickness=2,
        lineType=cv2.LINE_AA,
    )  # type: ignore

    cv2.circle(
        out,
        center=np.intp(center),  # type: ignore
        radius=5,
        color=(0, 255, 0),
        thickness=cv2.FILLED,
    )  # type: ignore


def draw_text(out: MatLike, text: str, *, position, color=(255, 255, 255), size=1, thickness=2):
    cv2.putText(
        out,
        text=text,
        org=np.intp(position),  # type: ignore
        fontFace=cv2.FONT_HERSHEY_SIMPLEX,
        fontScale=size,
        color=color,
        thickness=thickness,
        lineType=cv2.LINE_AA,
    )


def binary_to_colormask(mat: MatLike, white=(0, 0, 255), black=(0, 0, 0)):
    """Coverts a binary image into a mask image using the given colors. Useful for highlighting areas."""
    return np.where((mat == 255)[..., None], np.uint8(white), np.uint8(black))


def rotate(xy: tuple[float, float], degrees: float) -> tuple[float, float]:
    """2D vector rotation"""
    x, y = xy
    radians = np.deg2rad(degrees)
    a = np.sin(radians)
    b = np.cos(radians)
    return (x * b - y * a, y * b + x * a)
