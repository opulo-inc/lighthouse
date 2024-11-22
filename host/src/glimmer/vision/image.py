# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helpers for interacting with images via OpenCV."""

import os
from os import PathLike
from typing import Literal, Self, override

import cv2
import numpy as np
from cv2.typing import MatLike

from glimmer.common import canvas2d

type Colorspace = Literal["BGR", "RGB", "RGBA", "GRAY"]


class VisionImage(canvas2d.ImageBitmap):
    data: MatLike
    height: int
    width: int
    colorspace: Colorspace

    def __init__(self, data: MatLike, colorspace: Colorspace | None = None):
        super().__init__()
        self.data = data
        self.height, self.width = data.shape[:2]

        if colorspace is None:
            match data.shape[2]:
                case 1:
                    colorspace = "GRAY"
                case 3:
                    colorspace = "BGR"
                case 4:
                    colorspace = "RGBA"
                case _:
                    msg = "couldn't determine colorspace automatically"
                    raise ValueError(msg)

        self.colorspace = colorspace

    @override
    @classmethod
    def load(cls, filename: PathLike | str) -> Self:
        mat = cv2.imread(os.fspath(filename))
        return cls(mat)

    @classmethod
    def from_jpeg_bytes(cls, data: bytes) -> Self:
        mat = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_UNCHANGED)
        return cls(mat)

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

    def to_rgba(self):
        return self.to_colorspace("RGBA")

    def as_canvas_image(self) -> canvas2d.SkiaImageBitmap:
        self.to_rgba()
        return canvas2d.SkiaImageBitmap(self.data)

    @override
    def as_jpeg(self, quality: int = 80) -> bytes:
        _, buf = cv2.imencode(".jpg", self.data)
        return buf.tobytes()

    @override
    def as_png(self) -> bytes:
        _, buf = cv2.imencode(".png", self.data)
        return buf.tobytes()

    @override
    def as_array(self) -> np.ndarray:
        return self.data

    @override
    def as_bytes(self) -> bytes:
        return self.as_array().tobytes()

    @override
    def save(self, filename: PathLike | str):
        cv2.imwrite(os.fspath(filename), self.data)

    def __copy__(self) -> Self:
        return self.__class__(self.data.copy(), colorspace=self.colorspace)
