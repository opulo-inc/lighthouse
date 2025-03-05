# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from collections.abc import Sequence
from math import ceil
from typing import Any

from glimmer.common.canvas2d import Canvas, Color, SupportsImageData
from glimmer.common.math import Angle, Vec2D, Vec2DLike


class ImageGridChart:
    """Helper for plotting a chart containing a 2D grid of images."""

    def __init__(
        self,
        *,
        column_labels: Sequence[Any],
        row_labels: Sequence[Any],
        image_size: Vec2DLike,
        label_size: float | None,
        label_font_size: float | None = None,
        gap: float = 3,
        border_size: float = 1,
        border_color: Color = "#FFF",
    ):
        super().__init__()

        self.column_labels = column_labels
        self.row_labels = row_labels
        self.num_columns = len(self.column_labels)
        self.num_rows = len(self.row_labels)
        self.image_size = Vec2D.create(image_size)
        self.gap = gap
        self.border_size = border_size
        self.border_color = border_color

        if label_size is None:
            label_size = min(max(50, self.image_size.x * 0.25), 200)

        self.label_size = label_size

        self.width = ceil((self.num_columns * (self.image_size.x + self.gap)) + self.label_size)
        self.height = ceil((self.num_rows * (self.image_size.y + self.gap)) + self.label_size)

        self.canvas = Canvas(self.width, self.height)
        self.ctx = self.canvas.get_context()
        self.ctx.fill_style = "#000"
        self.ctx.fill_rect(0, 0, self.width, self.height)

        if label_font_size is None:
            # This picks a font size that'll fit within the label region.
            longest_label = max([*self.column_labels, *self.row_labels], key=lambda v: len(f"{v}"))
            self.ctx.font = "10px sans"
            dims = self.ctx.measure_text(longest_label)
            label_font_size = round(10 * ((self.label_size * 2) / dims.actual_bounding_box_right), 2)

        self.label_font_size = label_font_size

    def cell_xy(self, col: int, row: int) -> tuple[float, float]:
        dx = self.label_size + (col * (self.image_size.x + self.gap))
        dy = self.label_size + (row * (self.image_size.y + self.gap))
        return dx, dy

    def add_image(
        self,
        image: SupportsImageData,
        col: int,
        row: int,
        *,
        border_size: float | None = None,
        border_color: Color | None = None,
    ):
        dx, dy = self.cell_xy(col, row)
        self.ctx.draw_image(image, dx=dx, dy=dy, dwidth=self.image_size.x, dheight=self.image_size.y)

        border_size = border_size if border_size is not None else self.border_size
        border_color = border_color if border_color is not None else self.border_color
        self.ctx.stroke_style = border_color
        self.ctx.line_width = border_size
        self.ctx.stroke_rect(dx, dy, *self.image_size)

    def draw(self) -> Canvas:
        ctx = self.ctx

        # Draw axis lables
        ctx.font = f"{self.label_font_size:0.2f}px sans"
        ctx.line_width = 3
        ctx.stroke_style = "#000"
        ctx.fill_style = "#fff"
        ctx.text_baseline = "middle"
        ctx.text_align = "center"

        for col, xval in enumerate(self.column_labels):
            dx, _ = self.cell_xy(col, 0)
            dx += self.image_size.x / 2
            dy = self.label_size / 2
            ctx.stroke_text(f"{xval}", dx, dy)
            ctx.fill_text(f"{xval}", dx, dy)

        for row, yval in enumerate(self.row_labels):
            _, dy = self.cell_xy(0, row)
            dy += self.image_size.y / 2
            dx = self.label_size / 2

            ctx.save()
            ctx.translate(dx, dy)
            ctx.rotate(Angle(degrees=-45).radians)
            ctx.stroke_text(f"{yval}", 0, 0)
            ctx.fill_text(f"{yval}", 0, 0)
            ctx.restore()

        return self.canvas
