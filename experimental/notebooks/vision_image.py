# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helpers for interacting with images via OpenCV."""

import os
from collections.abc import Iterable
from os import PathLike
from typing import Any, Literal

import cv2
import numpy as np
import PIL.Image
from cv2.typing import MatLike

type Colorspace = Literal["BGR", "RGB", "GRAY"]


class VisionImage:
    def __init__(self, data: MatLike, colorspace="BGR"):
        super().__init__()
        self.data = data
        self.colorspace = colorspace

    @classmethod
    def load(cls, path: PathLike | str):
        mat = cv2.imread(os.fspath(path))
        return cls(mat)

    def save(self, path: PathLike | str):
        cv2.imwrite(os.fspath(path), self.data)

    def encode(self, ext: Literal[".jpg", ".png"] = ".jpg"):
        _, buf = cv2.imencode(ext, self.data)
        return buf

    def __copy__(self):
        return VisionImage(self.data.copy(), colorspace=self.colorspace)

    __deepcopy__ = __copy__
    copy = __copy__

    def as_image(self) -> PIL.Image.Image:
        self.to_rgb()
        return PIL.Image.fromarray(self.data)

    def _repr_png_(self) -> bytes | None:
        return self.encode(".png").tobytes()

    def _repr_jpeg_(self) -> bytes | None:
        return self.encode(".jpg").tobytes()

    def to_colorspace(self, dst: Colorspace):
        src = self.colorspace
        if src == dst:
            return self

        code = cv2.__dict__.get(f"COLOR_{src}2{dst}")

        if not code:
            msg = f"Can not convert from {src} to {dst}"
            raise ValueError(msg)

        self.data = cv2.cvtColor(src=self.data, code=code)
        self.colorspace = dst
        return self

    def to_grayscale(self):
        return self.to_colorspace("GRAY")

    def to_bgr(self):
        return self.to_colorspace("BGR")

    def to_rgb(self):
        return self.to_colorspace("RGB")


class VisionOps:
    def __init__(self, img: VisionImage):
        super().__init__()
        self.img = img

    def blur_median(self, ksize: int):
        # Ensure ksize is an odd integer
        ksize = ksize | 1
        cv2.medianBlur(src=self.img.data, ksize=ksize, dst=self.img.data)


type Color = tuple[int, int, int]


def _rgb_to_bgr(rgb: tuple[float, float, float]) -> tuple[float, float, float]:
    return (rgb[2], rgb[1], rgb[0])


def _normalize_circles(circles: Iterable[tuple[float, float, float]] | np.ndarray):
    # Normalize circles if needed.
    # HoughCircles returns an ndarray that looks like [[[x, y, r], [x, y, r], ...]]
    if isinstance(circles, np.ndarray) and len(circles.shape) == 3:
        circles = circles[0, :]
    return circles


class VisionDraw:
    def __init__(self, img: VisionImage):
        super().__init__()
        self.img = img.to_bgr()

    def draw_circle(
        self,
        x: float,
        y: float,
        radius: float,
        outline_color: Color = (255, 0, 0),
        center_color: Color = (0, 255, 0),
        thickness: float = 2,
    ):
        x = round(x)
        y = round(y)
        radius = round(radius)
        thickness = round(thickness)
        cv2.circle(
            img=self.img.data,
            center=(x, y),
            radius=radius,
            color=_rgb_to_bgr(outline_color),
            thickness=thickness,
            lineType=cv2.LINE_AA,
        )
        cv2.circle(
            img=self.img.data,
            center=(x, y),
            radius=4,
            color=_rgb_to_bgr(center_color),
            thickness=cv2.FILLED,
            lineType=cv2.LINE_AA,
        )

    def draw_circles(
        self,
        circles: Iterable[tuple[float, float, float]] | np.ndarray,
        outline_color: Color = (255, 0, 0),
        center_color: Color = (0, 255, 0),
        thickness: float = 2,
    ):
        for circle in _normalize_circles(circles):
            self.draw_circle(
                *circle,
                outline_color=outline_color,
                center_color=center_color,
                thickness=thickness,
            )
