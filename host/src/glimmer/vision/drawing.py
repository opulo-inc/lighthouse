# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helpers for drawing visualizations using Canvas2D"""

from __future__ import annotations

from collections.abc import Iterable
from types import EllipsisType
from typing import Literal, TypedDict, Unpack

import numpy as np

from glimmer.common import colormaps
from glimmer.common.canvas2d import (
    CanvasRenderingContext2D,
    Color,
    TextAlign,
    TextBaseline,
)
from glimmer.common.canvas2d.color import ensure_color4f
from glimmer.common.geometry import Angle, BBox2D, Matrix3, OBBox2D, TupleXYR, Vec2D, Vec2DLike

type ColorOrAuto = Color | Literal["auto"]
type ColorAutoOrNone = Color | Literal["auto"] | None


class Drawing:
    """Helper for drawing shapes and visualizations using Canvas2D.

    Extends the basic Canvas2D API with:

    - **stateless shape rendering** - all parameters for drawing a shape (stroke, fill, etc.) are submitted with the
      shape instead of having to set up state and then draw items.
    - **pre-transformed drawing** - transformations are applied to shapes *before* being rendered. With Canvas2D, you'd
      typically apply a transformation to the Canvas then draw the shape, this works, however, properties such as line
      thickness and text alignment become difficult since they are also affected by the transformation. Drawing applies
      transforms *before* drawing and leaves the canvas transform alone, allowing it to do nice things like always
      orient text right side up.
    """

    def __init__(self, context: CanvasRenderingContext2D):
        super().__init__()
        self.context = context

    @property
    def width(self) -> int:
        return self.context.canvas.width

    @property
    def height(self) -> int:
        return self.context.canvas.height

    def fill_stroke_and_outline(self, kw: DrawingKw | _BakedDrawingKw):
        kw = _bake_drawing_kw(kw)

        fill_color = kw["fill_color"]
        stroke_color = kw["stroke_color"]
        thickness = kw["thickness"]
        outline_color = kw["outline_color"]
        outline_thickness = kw["outline_thickness"]

        self.context.line_cap = "round"
        self.context.line_join = "round"

        if outline_color is not None and outline_thickness > 0:
            self.context.stroke_style = outline_color
            self.context.line_width = thickness * 1.5 + outline_thickness
            self.context.stroke()
        if fill_color is not None:
            self.context.fill_style = fill_color
            self.context.fill()
        if stroke_color is not None and thickness > 0:
            self.context.stroke_style = stroke_color
            self.context.line_width = thickness
            self.context.stroke()

    def draw_circle(
        self,
        x: float,
        y: float,
        radius: float,
        *,
        transform: Matrix3 | None = None,
        **kw: Unpack[DrawingKw],
    ) -> TupleXYR:
        if transform is not None and not transform.is_identity():
            x, y = transform.map_point(x, y)
            radius = transform.map_radius(radius)

        self.context.begin_path()
        self.context.circle(x, y, radius)
        self.fill_stroke_and_outline(kw)

        return x, y, radius

    def draw_rect(
        self,
        rect: BBox2D | tuple[Vec2DLike, Vec2DLike],
        *,
        transform: Matrix3 | None = None,
        **kw: Unpack[DrawingKw],
    ) -> BBox2D:
        start, end = (rect.start, rect.end) if isinstance(rect, BBox2D) else rect
        if transform is not None and not transform.is_identity():
            start, end = transform.map_points([start, end])

        left, top = map(float, start)
        right, bottom = map(float, end)

        self.context.begin_path()
        self.context.rect(left, top, right - left, bottom - top)
        self.fill_stroke_and_outline(kw)

        return BBox2D(start, end)

    def draw_rotated_rect(
        self,
        rect: OBBox2D,
        *,
        transform: Matrix3 | None = None,
        **kw: Unpack[DrawingKw],
    ) -> OBBox2D:
        if transform is not None and not transform.is_identity():
            rect = rect.transform(transform)

        self.context.begin_path()
        self.context.polygon(*[(x, y) for x, y in rect.corners])
        self.fill_stroke_and_outline(kw)

        return rect

    def draw_polyline(
        self,
        points: Iterable[Vec2DLike] | np.ndarray,
        *,
        closed: bool = False,
        transform: Matrix3 | None = None,
        **kw: Unpack[DrawingKw],
    ):
        if transform is not None and not transform.is_identity():
            points = transform.map_points(points)

        self.context.begin_path()
        first_point = None
        for n, point in enumerate(points):
            if n == 0:
                self.context.move_to(*point)
                first_point = point
            else:
                self.context.line_to(*point)

        if closed and first_point is not None:
            self.context.line_to(*first_point)

        if closed:
            self.context.close_path()

        self.fill_stroke_and_outline(kw)

    def draw_polygon(
        self,
        points: Iterable[Vec2DLike] | np.ndarray,
        *,
        transform: Matrix3 | None = None,
        **kw: Unpack[DrawingKw],
    ):
        self.draw_polyline(points, closed=True, transform=transform, **kw)

    def draw_text(
        self,
        x: float,
        y: float,
        text: str,
        font: str,
        *,
        baseline: TextBaseline = "top",
        align: TextAlign = "left",
        transform: Matrix3 | None = None,
        **kw: Unpack[DrawingKw],
    ):
        if transform is not None and not transform.is_identity():
            x, y = transform.map_point(x, y)

        self.context.line_cap = "round"
        self.context.line_join = "round"
        self.context.font = font
        self.context.text_baseline = baseline
        self.context.text_align = align

        baked_kw = _bake_drawing_kw(kw)

        if (outline_color := baked_kw["outline_color"]) is not None:
            self.context.stroke_style = outline_color
            self.context.line_width = baked_kw["thickness"] * 1.5 + baked_kw["outline_thickness"]
            self.context.stroke_text(text, x, y)

        self.context.fill_style = baked_kw["fill_color"] or "#0000"
        self.context.fill_text(text, x, y)

        if (stroke_color := baked_kw["stroke_color"]) is not None:
            self.context.stroke_style = stroke_color
            self.context.line_width = baked_kw["thickness"]
            self.context.stroke_text(text, x, y)

        return x, y

    def draw_crosshairs(
        self,
        x: float,
        y: float,
        radius: float,
        *,
        transform: Matrix3 | None = None,
        **kw: Unpack[DrawingKw],
    ):
        if transform is not None and not transform.is_identity():
            x, y = transform.map_point(x, y)
            radius = transform.map_radius(radius)

        self.context.begin_path()
        self.context.line_segment(x - radius, y, x + radius, y)
        self.context.line_segment(x, y - radius, x, y + radius)
        self.fill_stroke_and_outline(kw)

    def draw_grid(
        self,
        center: Vec2DLike,
        spacing: float,
        *,
        extents: BBox2D | None = None,
        transform: Matrix3 | None = None,
        **kw: Unpack[DrawingKw],
    ):
        """Draws a finite or infinite grid.

        If extents is provided, the grid will over cover the specified bounding box. If unspecified, the grid will
        cover the entire image.

        NOTE: Transform is only applied to the center and spacing of the grid, any rotation, skew, etc. will be ignored.
        """
        full_extents = BBox2D((0, 0), (self.width, self.height))

        if transform is not None and not transform.is_identity():
            center = transform.map_point(center)
            spacing = transform.map_radius(spacing)

        if extents is None:
            extents = full_extents
        else:
            extents = BBox2D(
                full_extents.constrain_point(extents.start),
                full_extents.constrain_point(extents.end),
            )

        thickness = kw.get("thickness", 0) + kw.get("outline_thickness", 0)
        outer_extents = extents.grow(thickness, thickness)

        center = Vec2D.create(center)
        cell_size = Vec2D.create(spacing, spacing)

        def snap_grid_bottom_right(point):
            p1 = point - center  # offset by grid center
            p2 = Vec2D(p1.x % spacing, p1.y % spacing)  # difference between p1 and the nearest top-left grid line
            p3 = point - p2  # adjust point to line on the nearest top-left grid line
            p4 = p3 + cell_size  # move point to the bottom-right grid line of its cell.
            return p4

        start_cell = snap_grid_bottom_right(outer_extents.start)
        end_cell = snap_grid_bottom_right(outer_extents.end)

        self.context.begin_path()

        for x in np.arange(start_cell.x, end_cell.x, spacing, dtype=float):
            self.context.line_segment(x, extents.y1, x, extents.y2)
        for y in np.arange(start_cell.y, end_cell.y, spacing, dtype=float):
            self.context.line_segment(extents.x1, y, extents.x2, y)

        self.fill_stroke_and_outline(kw)

    def _path_arrow(self, start: Vec2DLike, end: Vec2DLike, arm_length: float, transform: Matrix3 | None = None):
        start = Vec2D.create(start)
        end = Vec2D.create(end)

        if transform is not None and not transform.is_identity():
            start, end = transform.map_points((start, end))

        direction = (end - start).normalize()
        arm = direction.scale(arm_length)
        left_arm = end + arm.rotate(Angle(degrees=-135))
        right_arm = end + arm.rotate(Angle(degrees=135))

        self.context.move_to(*start)
        self.context.line_to(*end)
        self.context.move_to(*left_arm)
        self.context.line_to(*end)
        self.context.line_to(*right_arm)

        return start, end

    def draw_arrow(
        self,
        start: Vec2DLike,
        end: Vec2DLike,
        arm_length: float,
        *,
        transform: Matrix3 | None = None,
        **kw: Unpack[DrawingKw],
    ) -> tuple[Vec2D, Vec2D]:
        self.context.begin_path()
        start, end = self._path_arrow(start=start, end=end, arm_length=arm_length, transform=transform)
        self.fill_stroke_and_outline(kw)

        return start, end

    def draw_recticle(
        self,
        x: float,
        y: float,
        radius: float,
        direction: Vec2DLike | Angle,
        *,
        feature_size: float = 5,
        transform: Matrix3 | None = None,
        **kw: Unpack[DrawingKw],
    ) -> tuple[float, float, float]:
        ctx = self.context
        position = Vec2D.create(x, y)

        if transform is not None and not transform.is_identity():
            position = transform.map_point(position)
            direction = transform.map_direction(direction)
            radius = transform.map_radius(radius)

        if not isinstance(direction, Angle):
            direction = Vec2D.create(direction).angle()

        m_r = Matrix3.create_rotation(direction)
        v_xnorm = m_r @ Vec2D(1, 0)
        v_ynorm = m_r @ Vec2D(0, 1)

        # Markers are the points along the segmented crosshairs.
        # The Y axis does not have a directional arrow, its points are:
        #
        #  ●────┼────────────────●   ●──┼──●               ●────┼────●
        # -p4                  -p2  -p1   p1               p3        p4
        #
        # The X axes does have the directional arrow, its points are:
        #
        #  ●────┼────────────────●   ●──┼──●   ●────────────────┼──────>●
        # -p4                  -p2  -p1   p1  p2                        p5
        #
        # The `feature_size` determines the overall "scale" of the crosshair features, 5 is generally fine. The use of
        # `min()` below just ensures that the markers look readable at smaller radii.
        p1 = min(radius, feature_size)
        p2 = min(radius / 2 + 2, feature_size * 3)
        p3 = min(radius, radius - feature_size)
        p4 = min(radius * 1.5, radius + feature_size)
        p5 = min(radius * 2, radius + feature_size * 2)
        arrow_arm_length = min(radius, feature_size * 1.25)

        ctx.save()
        ctx.translate(*position)

        ctx.begin_path()

        # Reticle circle
        ctx.circle(0, 0, radius)

        # Y markers
        ctx.move_to(*(v_ynorm.scale(p1)))
        ctx.line_to(*(v_ynorm.scale(-p1)))  # smallest (inner) marker
        ctx.move_to(*(v_ynorm.scale(p3)))
        ctx.line_to(*(v_ynorm.scale(p4)))  # bottom (short) marker
        ctx.move_to(*(v_ynorm.scale(-p2)))
        ctx.line_to(*(v_ynorm.scale(-p4)))  # top (long) marker

        # X markers
        ctx.move_to(*(v_xnorm.scale(-p1)))
        ctx.line_to(*(v_xnorm.scale(p1)))
        ctx.move_to(*(v_xnorm.scale(-(p3))))
        ctx.line_to(*(v_xnorm.scale(-(p4))))

        # Direction arrow
        v_as = v_xnorm.scale(p2)
        v_ae = v_xnorm.scale(p5)
        self._path_arrow(v_as, v_ae, arm_length=arrow_arm_length)

        self.fill_stroke_and_outline(kw)
        ctx.restore()

        return position.x, position.y, radius

    def draw_histogram(
        self,
        histogram: np.ndarray,
        *,
        x: float = 0,
        y: float = 0,
        width: float | EllipsisType = ...,
        height: float | EllipsisType = ...,
        colormap: list[str] | Color = "#fff",
    ):
        ctx = self.context
        w = width if width is not ... else self.width
        h = height if height is not ... else self.height

        minima, maxima = np.min(histogram), np.max(histogram)
        num_buckets = len(histogram)

        xs = x + np.interp(np.arange(len(histogram)), [0, num_buckets], [0, w])
        heights = np.interp(histogram.flat, [minima, maxima], [0, h])

        if isinstance(colormap, str | tuple):
            colors = np.repeat([colormap], num_buckets)
        else:
            colors = colormaps.map(colormap, histogram.flat)

        bar_w = w / num_buckets
        y += h

        ctx.save()
        for x_n, h_n, color_n in zip(xs, heights, colors, strict=True):
            ctx.fill_style = color_n
            ctx.fill_rect(x_n, y, bar_w, -h_n)
        ctx.restore()


class DrawingKw(TypedDict, total=False):
    fill_color: Color | None
    fill_alpha: float
    stroke_color: Color | None
    stroke_alpha: float
    thickness: float
    outline_color: Color | None
    outline_thickness: float


class _BakedDrawingKw(TypedDict, total=True):
    fill_color: Color | None
    stroke_color: Color | None
    thickness: float
    outline_color: Color | None
    outline_thickness: float


def _bake_drawing_kw(kw: DrawingKw | _BakedDrawingKw) -> _BakedDrawingKw:
    fill_color = kw.get("fill_color", None)
    fill_alpha = kw.get("fill_alpha", 1)
    fill_color = _color_with_alpha(fill_color, fill_alpha)

    stroke_color = kw.get("stroke_color", None)
    stroke_alpha = kw.get("stroke_alpha", 1)
    stroke_color = _color_with_alpha(stroke_color, stroke_alpha)

    outline_color = kw.get("outline_color", None)

    thickness = kw.get("thickness", 0)
    outline_thickness = kw.get("outline_thickness", 0)

    return _BakedDrawingKw(
        fill_color=fill_color,
        stroke_color=stroke_color,
        outline_color=outline_color,
        thickness=thickness,
        outline_thickness=outline_thickness,
    )


def _color_with_alpha(color, alpha) -> Color | None:
    if color is None or color is ...:
        return None
    if alpha in {1, ...}:
        return color

    color = ensure_color4f(color)
    color = (*color[:3], color[3] * alpha)
    return color
