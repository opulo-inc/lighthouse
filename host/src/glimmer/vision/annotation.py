# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helpers for annotating images using Canvas2d"""

from __future__ import annotations

from collections.abc import Iterable
from math import ceil
from pathlib import Path
from typing import Protocol, Self, override, runtime_checkable

from glimmer.common import canvas2d
from glimmer.common.math import Vec2D


@runtime_checkable
class IHasAnnotate(Protocol):
    def __annotate__(self, annotations: Annotator, **kwargs):
        pass


class Annotator(canvas2d.IHasImageData):
    def __init__(self, src: canvas2d.IImageBitmap | canvas2d.IHasImageData | Self):
        super().__init__()

        if isinstance(src, Annotator):
            self.canvas = src.canvas
        else:
            self.canvas = canvas2d.Canvas.from_image(src)

        self.width = self.canvas.width
        self.height = self.canvas.height
        self.context = self.canvas.get_context()
        self.context.font = "16px sans-serif"

    def to_image(self) -> canvas2d.IImageBitmap:
        return self.canvas.to_image()

    def save(self, filename: str | Path, quality: float | None = None):
        return self.to_image().save(filename, quality=quality)

    def encode(self, format: canvas2d.EncodedImageFormat, quality: float | None = None) -> bytes:  # noqa: A002
        return self.to_image().encode(format, quality=quality)

    @override
    def __image_data__(self) -> canvas2d.ImageData:
        return self.to_image().__image_data__()

    def _repr_png_(self) -> bytes | None:
        return self.encode("png")

    def _repr_jpeg_(self) -> bytes | None:
        return self.encode("jpg")

    def annotate(self, other: IHasAnnotate | Iterable[IHasAnnotate], **kwargs):
        if isinstance(other, IHasAnnotate):
            other.__annotate__(self, **kwargs)
            return

        for n, item in enumerate(other):
            kwargs["n"] = n
            item.__annotate__(self, **kwargs)

    def darken(self, amount: float):
        self.context.fill_style = (0, 0, 0, amount)
        self.context.fill_rect(0, 0, self.width, self.height)

    def draw_label(self, text: str, x: float, y: float, *, color: canvas2d.Color = (1, 1, 1, 1)):
        self.context.fill_style = color
        self.context.global_composite_operation = "difference"
        self.context.fill_text(text, x, y)
        self.context.global_composite_operation = "source-over"

    def draw_circle(
        self,
        x: float,
        y: float,
        radius: float,
        *,
        label: str | None = None,
        outline_color: canvas2d.Color = (1, 0, 0, 1),
        fill_color: canvas2d.Color = (1, 0, 0, 0.2),
        center_color: canvas2d.Color = (0, 1, 0, 1),
        label_color: canvas2d.Color = (1, 1, 1, 1),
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

        if label:
            self.draw_label(
                label,
                x + radius,
                y + radius / 2,
                color=label_color,
            )

    def draw_circles(self, circles: Iterable[tuple[float, float, float]], **kwargs):
        for circle in circles:
            self.draw_circle(*circle, **kwargs)

    def draw_crosshairs(
        self,
        *,
        center: Vec2D | None = None,
        color: canvas2d.Color = (0, 1, 1, 1),
        thickness: float = 2,
    ):
        w = self.canvas.width
        h = self.canvas.height
        if center is None:
            center = Vec2D(w / 2, h / 2)
        cx, cy = center

        self.context.save()
        self.context.global_composite_operation = "difference"
        self.context.line_width = thickness
        self.context.stroke_style = color
        self.context.begin_path()
        self.context.line_segment(cx, 0, cx, h)
        self.context.line_segment(0, cy, w, cy)
        self.context.stroke()
        self.context.restore()

    def draw_grid(
        self,
        *,
        center: Vec2D | None = None,
        spacing: float = 10,
        color: canvas2d.Color = (0.5, 1, 1, 0.4),
        thickness: float = 1,
    ):
        w = self.canvas.width
        h = self.canvas.height
        if center is None:
            center = Vec2D(w / 2, h / 2)
        cx, cy = center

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
