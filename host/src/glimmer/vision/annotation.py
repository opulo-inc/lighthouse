# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helpers for annotating images using Canvas2d"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from math import ceil
from typing import Protocol, Self, override, runtime_checkable

from glimmer.common import colormaps
from glimmer.common.canvas2d import (
    Canvas,
    Color,
    GlobalCompositeOperation,
    IImageBitmap,
    ImageData,
    ImageMIMETypeOrAlias,
    SupportsImageData,
)
from glimmer.common.canvas2d.internals import ImageEncodingWithToImageMixin
from glimmer.common.canvas2d.types import PathLike
from glimmer.common.math import Vec2D, Vec2DLike


@runtime_checkable
class SupportsAnnotate(Protocol):
    def __annotate__(self, annotations: Annotator, **kwargs):
        pass


@dataclass(slots=True)
class AnnotationStyles:
    label_font = '16px "Noto Sans", sans-serif'
    label_color: Color = "#FFFFFF"
    grid_color: Color = "rgb(0% 100% 100% / 30%)"
    grid_thickness: float = 1
    grid_blend: GlobalCompositeOperation = "source-over"
    crosshair_color: Color = "rgb(0% 80% 80% / 90%)"
    crosshair_thickness: float = 3
    crosshair_blend: GlobalCompositeOperation = "source-over"
    circle_thickness: float = 3
    circle_center_thickness: float = 4
    circle_stroke_alpha: float = 0.8
    circle_fill_alpha: float = 0.1

    qualitative_colormap: list[str] = field(default_factory=colormaps.qualitative_light)


class Annotator(ImageEncodingWithToImageMixin):
    def __init__(self, src: IImageBitmap | SupportsImageData | Self):
        super().__init__()

        if isinstance(src, Annotator):
            self.canvas = src.canvas
        else:
            self.canvas = Canvas.from_image(src)

        self.width = self.canvas.width
        self.height = self.canvas.height
        self.context = self.canvas.get_context()
        self.styles = AnnotationStyles()
        self._n = 0

    @override
    def to_image(self) -> IImageBitmap:
        return self.canvas.to_image()

    @override
    def save(self, filename: PathLike, quality: float | None = None):
        return self.to_image().save(filename, quality=quality)

    @override
    def encode(self, mime_type: ImageMIMETypeOrAlias = "image/png", quality: float | None = None) -> bytes:
        return self.to_image().encode(mime_type=mime_type, quality=quality)

    @override
    def __image_data__(self) -> ImageData:
        return self.to_image().__image_data__()

    @override
    def _repr_png_(self) -> bytes | None:
        return self.encode("png")

    @override
    def _repr_jpeg_(self) -> bytes | None:
        return self.encode("jpg")

    def next_qualitative_color(self):
        color = colormaps.nth(self.styles.qualitative_colormap, self._n)
        self._n += 1
        return color

    def annotate(self, other: SupportsAnnotate | Iterable[SupportsAnnotate], **kwargs):
        if isinstance(other, SupportsAnnotate):
            other.__annotate__(self, **kwargs)
            return

        for n, item in enumerate(other):
            kwargs["n"] = n
            item.__annotate__(self, **kwargs)

    def darken(self, amount: float):
        self.context.fill_style = (0, 0, 0, amount)
        self.context.fill_rect(0, 0, self.width, self.height)

    def draw_label(
        self,
        text: str,
        x: float,
        y: float,
        *,
        color: Color | None = None,
        font: str | None = None,
    ):
        self.context.font = font if font else self.styles.label_font
        self.context.fill_style = color if color else self.styles.label_color
        self.context.fill_text(text, x, y)

    def draw_circle(
        self,
        x: float,
        y: float,
        radius: float,
        *,
        label: str | None = None,
        color: Color | None = None,
        thickness: float | None = None,
        center_thickness: float | None = None,
        stroke_alpha: float | None = None,
        fill_alpha: float | None = None,
    ):
        color = color if color else self.next_qualitative_color()
        thickness = thickness if thickness is not None else self.styles.circle_thickness
        center_thickness = center_thickness if center_thickness is not None else self.styles.circle_center_thickness
        stroke_alpha = stroke_alpha if stroke_alpha is not None else self.styles.circle_stroke_alpha
        fill_alpha = fill_alpha if fill_alpha is not None else self.styles.circle_fill_alpha

        self.context.line_width = thickness
        self.context.fill_style = color
        self.context.stroke_style = color

        self.context.begin_path()
        self.context.circle(x, y, radius)

        self.context.global_alpha = fill_alpha
        self.context.fill()

        self.context.global_alpha = stroke_alpha
        self.context.stroke()

        self.context.begin_path()
        self.context.line_segment(x - radius, y, x + radius, y)
        self.context.line_segment(x, y - radius, x, y + radius)
        self.context.stroke()

        self.context.begin_path()
        self.context.circle(x, y, center_thickness)
        self.context.fill()

        self.context.global_alpha = 1
        if label:
            self.draw_label(
                label,
                x + radius * 3 / 4,
                y + radius * 3 / 4,
                color=color,
            )

    def draw_crosshairs(
        self,
        *,
        center: Vec2DLike | None = None,
        color: Color | None = None,
        thickness: float | None = None,
        blend: GlobalCompositeOperation | None = None,
    ):
        w = self.canvas.width
        h = self.canvas.height
        if center is None:
            center = Vec2D(w / 2, h / 2)
        cx, cy = Vec2D.create(center)

        self.context.save()
        self.context.global_composite_operation = blend if blend else self.styles.crosshair_blend
        self.context.line_width = thickness if thickness else self.styles.crosshair_thickness
        self.context.stroke_style = color if color else self.styles.crosshair_color
        self.context.begin_path()
        self.context.line_segment(cx, 0, cx, h)
        self.context.line_segment(0, cy, w, cy)
        self.context.stroke()
        self.context.restore()

    def draw_grid(
        self,
        *,
        center: Vec2DLike | None = None,
        spacing: float = 10,
        color: Color | None = None,
        thickness: float | None = None,
        blend: GlobalCompositeOperation | None = None,
    ):
        w = self.canvas.width
        h = self.canvas.height
        if center is None:
            center = Vec2D(w / 2, h / 2)
        cx, cy = Vec2D.create(center)

        h_steps = ceil(w / spacing) // 2
        v_steps = ceil(h / spacing) // 2

        self.context.save()
        self.context.global_composite_operation = blend if blend else self.styles.grid_blend
        self.context.line_width = thickness if thickness else self.styles.grid_thickness
        self.context.stroke_style = color if color else self.styles.grid_color
        self.context.begin_path()

        for n in range(-h_steps, h_steps + 1):
            x = cx + (n * spacing)
            self.context.line_segment(x, 0, x, h)
        for n in range(-v_steps, v_steps + 1):
            y = cy + (n * spacing)
            self.context.line_segment(0, y, w, y)

        self.context.stroke()
        self.context.restore()
