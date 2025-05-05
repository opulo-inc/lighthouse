# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

import math
from collections.abc import Sequence
from math import ceil
from typing import Any, override

from glimmer.common import canvas2d
from glimmer.common.canvas2d import Canvas, Color, IImageBitmap, ImageBitmap, SupportsImageData, TextMetrics
from glimmer.common.canvas2d.internals import ImageEncodingWithToImageMixin
from glimmer.common.canvas2d.skia import measure_text
from glimmer.common.geometry import Vec2, Vec2Like

from .save_helpers import log_image_save, make_image_filename


class ImageGridChart(ImageEncodingWithToImageMixin):
    """Helper for plotting a chart containing a 2D grid of images."""

    rows: int
    columns: int
    row_labels: Sequence[str] | None
    column_labels: Sequence[str] | None
    cell_size: Vec2
    label_padding: Vec2
    font: str

    def __init__(
        self,
        *,
        columns: int,
        rows: int,
        cell_size: Vec2Like,
        column_labels: Sequence[Any] | None = None,
        row_labels: Sequence[Any] | None = None,
        cell_have_labels: bool = False,
        label_size: float | None = None,
        label_color: Color = "#fff",
        gap: float = 3,
        border_size: float = 1,
        border_color: Color = "#fff",
    ):
        super().__init__()

        self.rows = rows
        self.columns = columns
        self.column_labels = list(map(str, column_labels)) if column_labels is not None else None
        self.row_labels = list(map(str, row_labels)) if row_labels is not None else None
        self.cell_size = Vec2(cell_size)
        self.cells_have_labels = cell_have_labels
        self.gap = gap
        self.border_size = border_size
        self.border_color = border_color

        if label_size is None:
            label_size = max(10, min(self.cell_size.y * 0.1, 24))
        self.label_size = label_size
        self.label_color = label_color
        self.font = f"{self.label_size:0.2f}px sans"

        pad_top, pad_left = 0, 0

        if self.column_labels:
            longest_label_height = _measure_longest(
                self.column_labels, font=self.font, max_width=self.cell_size.x
            ).height
            pad_top = min(longest_label_height + self.label_size, self.cell_size.y)

        if self.row_labels:
            longest_label_width = _measure_longest(
                self.row_labels, font=self.font, max_width=self.cell_size.x
            ).actual_bounding_box_right
            pad_left = min(longest_label_width + self.label_size, self.cell_size.y)

        self.label_padding = Vec2(pad_left, pad_top)

        self._x_step = self.cell_size.x + self.gap + self.border_size * 2
        self._y_step = self.cell_size.y + self.gap + self.border_size * 2

        if cell_have_labels:
            self._y_step += self.label_size * 2

        self.width = ceil(self.label_padding.x + (self.columns * self._x_step))
        self.height = ceil(self.label_padding.y + (self.rows * self._y_step))

        self.canvas = Canvas(self.width, self.height)
        self.ctx = self.canvas.get_context()
        self.ctx.fill_style = "#000"
        self.ctx.fill_rect(0, 0, self.width, self.height)
        self.ctx.font = self.font

    def column_label_xy(self, col: int) -> tuple[float, float]:
        cx, _, cw, _ = self.cell_xywh(col, 0)
        lx = cx + cw / 2
        ly = self.label_padding.y / 2
        return lx, ly

    def row_label_xy(self, row: int) -> tuple[float, float]:
        _, cy, _, ch = self.cell_xywh(0, row)
        ly = cy + ch / 2
        lx = self.label_padding.x / 2
        return lx, ly

    def cell_xy(self, col: int, row: int) -> tuple[float, float]:
        px, py = self.label_padding
        sx, sy = self._x_step, self._y_step
        bs = self.border_size
        cx = px + (col * sx) + bs
        cy = py + (row * sy) + bs
        return cx, cy

    def cell_xywh(self, col: int, row: int) -> tuple[float, float, float, float]:
        cx, cy = self.cell_xy(col, row)
        cw, ch = self.cell_size
        return cx, cy, cw, ch

    def cell_label_xy(self, col: int, row: int) -> tuple[float, float]:
        cx, cy, cw, ch = self.cell_xywh(col, row)
        bs = self.border_size
        ls = self.label_size
        lx = cx + cw / 2
        ly = cy + ch + bs + ls
        return lx, ly

    def cell_border_xywh(self, col: int, row: int, size: float | None = None) -> tuple[float, float, float, float]:
        if size is None:
            size = self.border_size

        cx, cy, cw, ch = self.cell_xywh(col, row)
        size_h = size / 2
        bx = cx - size_h
        by = cy - size_h
        bw = cw + size
        bh = ch + size
        return bx, by, bw, bh

    def draw_cell(
        self,
        col: int,
        row: int,
        *,
        image: SupportsImageData | None = None,
        label: str | None = None,
        label_color: Color | None = None,
        border_size: float | None = None,
        border_color: Color | None = None,
    ):
        if label:
            self.draw_cell_label(col, row, label, label_color)

        self.draw_cell_border(col, row, size=border_size, color=border_color)

        self.draw_cell_image(col, row, image)

    def draw_cell_image(self, col: int, row: int, image: SupportsImageData | None):
        if image is None:
            return

        if not isinstance(image, IImageBitmap):
            image = ImageBitmap(image)

        cx, cy, cw, ch = self.cell_xywh(col, row)
        iw, ih = image.width, image.height

        i_aspect = iw / ih
        c_aspect = cw / ch

        dx, dy, dw, dh = cx, cy, cw, ch

        if i_aspect > c_aspect:
            # image wider than cell
            dh = cw / i_aspect
            dy = cy + (ch - dh) / 2
        else:
            # image taller than cell
            dw = ch * i_aspect
            dx = cx + (cw - dw) / 2

        ctx = self.ctx
        ctx.draw_image(image, dx=dx, dy=dy, dwidth=dw, dheight=dh)

    def draw_cell_border(self, col: int, row: int, *, size: float | None = None, color: Color | None = None):
        ctx = self.ctx
        color = color if color is not None else self.border_color
        size = size if size is not None else self.border_size

        bx, by, bw, bh = self.cell_border_xywh(col, row, size=size)

        ctx.stroke_style = color
        ctx.line_width = size
        ctx.stroke_rect(bx, by, bw, bh)

    def draw_column_label(self, col: int, label: str, color: Color | None = None):
        lx, ly = self.column_label_xy(col)
        self.draw_label(lx, ly, label, color=color)

    def draw_column_labels(self):
        for col, label in enumerate(self.column_labels or []):
            self.draw_column_label(col, label)

    def draw_row_label(self, row: int, label: str, color: Color | None = None):
        ctx = self.ctx
        lx, ly = self.row_label_xy(row)
        ctx.save()
        ctx.translate(lx, ly)
        ctx.rotate(math.radians(-45))
        self.draw_label(0, 0, label, color=color)
        ctx.restore()

    def draw_row_labels(self):
        for row, label in enumerate(self.row_labels or []):
            self.draw_row_label(row, label)

    def draw_axis_labels(self):
        self.draw_column_labels()
        self.draw_row_labels()

    def draw_cell_label(self, col: int, row: int, label: str, color: Color | None = None):
        lx, ly = self.cell_label_xy(col, row)
        self.draw_label(lx, ly, label, color)

    def draw_label(self, x: float, y: float, label: str, color: Color | None = None):
        ctx = self.ctx
        ctx.font = self.font
        ctx.line_width = 3
        ctx.stroke_style = "#000"
        ctx.fill_style = color or self.label_color
        ctx.text_baseline = "middle"
        ctx.text_align = "center"
        cw = self.cell_size.x
        ctx.stroke_text(label, x, y, max_width=cw)
        ctx.fill_text(label, x, y, max_width=cw)

    def draw(self) -> Canvas:
        self.draw_axis_labels()
        return self.canvas

    @override
    def to_image(self) -> IImageBitmap:
        return self.canvas.to_image()

    @override
    def save(self, filename: canvas2d.FSPathLike, quality: float | None = None, *, unique: bool = True):
        filename = make_image_filename(filename, unique=unique)
        super().save(filename=filename, quality=quality)
        log_image_save(filename)


def _measure_longest(strs: list[str], *, font: str, max_width: float) -> TextMetrics:
    longest = max(strs, key=lambda v: len(v))
    return measure_text(longest, max_width=max_width, font=font)
