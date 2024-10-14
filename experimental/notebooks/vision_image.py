# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helpers for interacting with images via OpenCV."""

import os
from collections.abc import Iterable
from math import ceil
from os import PathLike
from typing import Literal, Self

import cv2
from cv2.typing import MatLike
from glimmer.common import canvas2d
from glimmer.common.canvas2d.skia import SkiaImageBitmap
from glimmer.common.canvas2d.types import ImageBitmap

type Colorspace = Literal["BGR", "RGB", "RGBA", "GRAY"]


class VisionImage:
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

    def as_image_bitmap(self) -> canvas2d.SkiaImageBitmap:
        self.to_rgba()
        return canvas2d.SkiaImageBitmap(self.data)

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

    def to_rgba(self):
        return self.to_colorspace("RGBA")


class VisionOps:
    def __init__(self, img: VisionImage):
        super().__init__()
        self.img = img

    def blur_median(self, ksize: int):
        ksize = ksize | 1  # Ensure ksize is an odd integer
        cv2.medianBlur(src=self.img.data, ksize=ksize, dst=self.img.data)

    def detect_circles(
        self,
        blur: int = 5,
        min_dist: float = 50,
        threshold: int = 300,
        circularity: float = 0.92,
        min_radius: float = 30,
        max_radius: float = 100,
        max_results: int = 20,
    ) -> list[tuple[float, float, float]]:
        self.img.to_grayscale()

        if blur > 0:
            self.blur_median(blur)

        min_dist = round(min_dist)
        min_radius = round(min_radius)
        max_radius = round(max_radius)

        circles = cv2.HoughCircles(
            self.img.data,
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


class VisionAnnotate:
    def __init__(self, src: VisionImage | Self | ImageBitmap | VisionOps):
        super().__init__()
        match src:
            case VisionAnnotate():
                self.canvas = src.canvas
            case VisionImage():
                self.canvas = canvas2d.SkiaCanvas.from_image(src.as_image_bitmap())
            case VisionOps():
                self.canvas = canvas2d.SkiaCanvas.from_image(src.img.as_image_bitmap())
            case SkiaImageBitmap():
                self.canvas = canvas2d.SkiaCanvas.from_image(src)
            case _:
                msg = f"src must be a VisionImage, VisionAnnotate, or SkiaImageBitmap, got {src!r}"
                raise ValueError(msg)

        self.context = self.canvas.get_context()
        self.context.font = "16px Roboto"

    def get_snapshot(self):
        return self.canvas.get_snapshot()

    def _repr_png_(self) -> bytes | None:
        return self.get_snapshot()._repr_png_()  # pyright: ignore[reportPrivateUsage]

    def _repr_jpeg_(self) -> bytes | None:
        return self.get_snapshot()._repr_jpeg_()  # pyright: ignore[reportPrivateUsage]

    def draw_circle(
        self,
        x: float,
        y: float,
        radius: float,
        *,
        outline_color: canvas2d.Color = (1, 0, 0),
        fill_color: canvas2d.Color = (1, 0, 0, 0.2),
        center_color: canvas2d.Color = (0, 1, 0),
        thickness: float = 2,
    ):
        self.context.line_width = thickness
        self.context.fill_style = fill_color
        self.context.stroke_style = outline_color
        self.context.begin_path()
        self.context.circle(x, y, radius)
        self.context.fill()
        self.context.stroke()

        self.context.stroke_style = outline_color
        self.context.begin_path()
        self.context.line_segment(x - radius, y, x + radius, y)
        self.context.line_segment(x, y - radius, x, y + radius)
        self.context.stroke()

        self.context.fill_style = center_color
        self.context.begin_path()
        self.context.circle(x, y, thickness * 2)
        self.context.fill()

    def draw_circles(self, circles: Iterable[tuple[float, float, float]], **kwargs):
        for circle in circles:
            self.draw_circle(*circle, **kwargs)

    def annotate_circle(self, x: float, y: float, radius: float, *, label: str):
        self.draw_circle(x, y, radius)
        self.draw_label(f"{label} ⍉{radius*2:0.0f}", x + 5, y)

    def annotate_circles(self, circles: Iterable[tuple[float, float, float]]):
        for n, circle in enumerate(circles):
            self.annotate_circle(*circle, label=f"{n}")

    def draw_label(
        self, text: str, x: float, y: float, *, color: canvas2d.Color = (1, 1, 1, 1)
    ):
        self.context.fill_style = color
        self.context.global_composite_operation = "difference"
        self.context.fill_text(text, x, y)
        self.context.global_composite_operation = "source-over"

    def draw_crosshairs(
        self, *, color: canvas2d.Color = (0, 1, 1), thickness: float = 2
    ):
        w = self.canvas.width
        h = self.canvas.height

        self.context.save()
        self.context.global_composite_operation = "difference"
        self.context.line_width = thickness
        self.context.stroke_style = color
        self.context.begin_path()
        self.context.line_segment(w / 2, 0, w / 2, h)
        self.context.line_segment(0, h / 2, w, h / 2)
        self.context.stroke()
        self.context.restore()

    def draw_grid(
        self,
        *,
        spacing: float = 10,
        color: canvas2d.Color = (0.5, 1, 1, 0.4),
        thickness: float = 1,
    ):
        w = self.canvas.width
        h = self.canvas.height
        cx = w / 2
        cy = h / 2

        h_steps = ceil(w / spacing) // 2
        v_steps = ceil(h / spacing) // 2

        self.context.save()
        self.context.global_composite_operation = "difference"
        self.context.line_width = thickness
        self.context.stroke_style = color
        self.context.begin_path()

        for n in range(-h_steps, h_steps + 1):
            x = cx + (n * spacing)
            self.context.line_segment(x, 0, x, h)
        for n in range(-v_steps, v_steps + 1):
            y = cy + (n * spacing)
            self.context.line_segment(0, y, w, y)

        self.context.stroke()
        self.context.restore()
