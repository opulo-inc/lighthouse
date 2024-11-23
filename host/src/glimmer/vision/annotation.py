# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helpers for annotating images using Canvas2d"""

from __future__ import annotations

from collections.abc import Iterable
from math import ceil
from os import PathLike
from typing import Self, override

from numpy import ndarray

from glimmer.common import canvas2d

from .image import VisionImage


class ImageAnnotations(canvas2d.IImageBitmap):
    def __init__(self, src: canvas2d.IImageBitmap):
        super().__init__()
        match src:
            case ImageAnnotations():
                self.canvas = src.canvas
            case VisionImage():
                self.canvas = canvas2d.Canvas.from_image(src.as_canvas_image())
            case canvas2d.ImageBitmap():
                self.canvas = canvas2d.Canvas.from_image(src)
            case _:
                msg = f"src must be a Image, ImageAnnotations, or ImageBitmap, got {src!r}"
                raise ValueError(msg)

        self.width = self.canvas.width
        self.height = self.canvas.height
        self.context = self.canvas.get_context()
        self.context.font = "16px sans-serif"

    def as_canvas_image(self) -> canvas2d.ImageBitmap:
        return self.canvas.get_snapshot()

    @override
    @classmethod
    def load(cls, filename: str | PathLike) -> Self:
        return cls(canvas2d.ImageBitmap.load(filename))

    @override
    def as_jpeg(self, quality: int = 80) -> bytes:
        return self.as_canvas_image().as_jpeg(quality=quality)

    @override
    def as_png(self) -> bytes:
        return self.as_canvas_image().as_png()

    @override
    def as_array(self) -> ndarray:
        return self.as_canvas_image().as_array()

    @override
    def as_bytes(self) -> bytes:
        return self.as_array().tobytes()

    @override
    def save(self, filename: PathLike | str):
        return self.as_canvas_image().save(filename)

    def __copy__(self) -> Self:
        return self.__class__(self.as_canvas_image())

    def as_vision_image(self) -> VisionImage:
        return VisionImage(self.canvas.get_snapshot().as_array(), colorspace="RGBA")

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

    def draw_label(self, text: str, x: float, y: float, *, color: canvas2d.Color = (1, 1, 1, 1)):
        self.context.fill_style = color
        self.context.global_composite_operation = "difference"
        self.context.fill_text(text, x, y)
        self.context.global_composite_operation = "source-over"

    def draw_crosshairs(self, *, color: canvas2d.Color = (0, 1, 1), thickness: float = 2):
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
