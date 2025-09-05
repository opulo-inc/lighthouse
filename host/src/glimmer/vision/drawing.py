# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helpers for drawing visualizations using Canvas2D"""

from __future__ import annotations

import contextlib
from collections.abc import Generator, Iterable
from dataclasses import dataclass
from types import EllipsisType
from typing import SupportsFloat, TypedDict, Unpack, cast, override

import numpy as np

from glimmer.common import colormaps
from glimmer.common.canvas2d import (
    CanvasRenderingContext2D,
    Color,
    ICanvas,
    IImageBitmap,
    TextAlign,
    TextBaseline,
)
from glimmer.common.canvas2d.color import ensure_color4f
from glimmer.common.canvas2d.internals import ImageEncodingWithToImageMixin
from glimmer.common.geometry import Angle, BBox2, Matrix3, OBBox2, Vec2, Vec2Like
from glimmer.common.geometry.angle import AngleOrDegrees
from glimmer.common.numpy_ext import Float64Array


class Drawing(ImageEncodingWithToImageMixin):
    """Helper for drawing shapes and visualizations using Canvas2D.

    Extends the basic Canvas2D API with:

    - **stateless shape rendering** - all parameters for drawing a shape (stroke, fill, etc.) are submitted with the
      shape instead of having to set up state and then draw items.
    - **transform-independent properties** - with typical canvas operations properties such as line thickness, text
      sizing, and text alignment can become difficult to control since they are also affected by transformations.
      `Drawing` handles keeping these properties consistent regardless of transformations, allowing it to do nice
      things like always orient text right side up.
    """

    def __init__(self, context: CanvasRenderingContext2D):
        super().__init__()
        self.context = context

    @property
    def canvas(self) -> ICanvas:
        return self.context.canvas

    @property
    def width(self) -> int:
        return self.context.canvas.width

    @property
    def height(self) -> int:
        return self.context.canvas.height

    @override
    def to_image(self) -> IImageBitmap:
        return self.canvas.to_image()

    @contextlib.contextmanager
    def draw_context(self, kw: DrawingKw) -> Generator[tuple[CanvasRenderingContext2D, _DrawingOptions]]:
        """A context manager that sets up the drawing context on enter, yields the context, and then finishes drawing
        a path on exit. Useful for drawing more complicated shapes."""
        ctx = self.context
        opts = _DrawingOptions.create(kw)

        ctx.save()

        try:
            opts.apply_transform(ctx)

            ctx.begin_path()

            yield ctx, opts

            self._finish_path(opts)

        finally:
            ctx.restore()

    def _finish_path(self, opts: _DrawingOptions, *, use_inverses: bool = True):
        ctx = self.context

        opts.apply_common(ctx)

        if opts.apply_outline(ctx, use_inverses=use_inverses):
            ctx.stroke()
        if opts.apply_fill(ctx):
            ctx.fill()
        if opts.apply_stroke(ctx, use_inverses=use_inverses):
            ctx.stroke()

    def draw_circle(
        self,
        x: float,
        y: float,
        radius: float,
        **kw: Unpack[DrawingKw],
    ):
        with self.draw_context(kw) as (ctx, _):
            ctx.circle(x, y, radius)

    def draw_rect(
        self,
        rect: BBox2 | tuple[Vec2Like, Vec2Like],
        **kw: Unpack[DrawingKw],
    ):
        start, end = (rect.start, rect.end) if isinstance(rect, BBox2) else rect
        left, top = start
        right, bottom = end

        with self.draw_context(kw) as (ctx, _):
            ctx.rect(left, top, right - left, bottom - top)

    def draw_rotated_rect(
        self,
        rect: OBBox2,
        **kw: Unpack[DrawingKw],
    ):
        with self.draw_context(kw) as (ctx, _):
            ctx.polygon(*[(x, y) for x, y in rect.corners])

    def draw_polyline(
        self,
        points: Iterable[Vec2Like] | np.ndarray,
        *,
        closed: bool = False,
        **kw: Unpack[DrawingKw],
    ):
        with self.draw_context(kw) as (ctx, _):
            first_point = None
            for n, point in enumerate(points):
                if n == 0:
                    ctx.move_to(*point)
                    first_point = point
                else:
                    ctx.line_to(*point)

            if closed and first_point is not None:
                ctx.line_to(*first_point)

            if closed:
                ctx.close_path()

    def draw_polygon(
        self,
        points: Iterable[Vec2Like] | np.ndarray,
        **kw: Unpack[DrawingKw],
    ):
        with self.draw_context(kw) as (ctx, _):
            ctx.polygon(*[(x, y) for x, y in points])

    def draw_circular_arc(
        self,
        x: float,
        y: float,
        radius: float,
        start: Angle,
        end: Angle,
        *,
        counterclockwise: bool = False,
        **kw: Unpack[DrawingKw],
    ):
        with self.draw_context(kw) as (ctx, _):
            ctx.arc(x, y, radius, start=start.radians, end=end.radians, counterclockwise=counterclockwise)

    def draw_text(
        self,
        x: float,
        y: float,
        text: str,
        font: str,
        *,
        baseline: TextBaseline = "top",
        align: TextAlign = "left",
        **kw: Unpack[DrawingKw],
    ):
        kw.setdefault("fill_color", "#0000")
        opts = _DrawingOptions.create(kw)
        ctx = self.context

        if not opts.transform_is_identity:
            x, y = opts.transform.map_point(x, y)

        opts.apply_common(ctx)
        ctx.font = font
        ctx.text_baseline = baseline
        ctx.text_align = align

        if opts.apply_outline(ctx, use_inverses=False):
            ctx.stroke_text(text, x, y)
        if opts.apply_fill(ctx):
            ctx.fill_text(text, x, y)
        if opts.apply_stroke(ctx, use_inverses=False):
            ctx.stroke_text(text, x, y)

    def draw_crosshairs(
        self,
        x: float,
        y: float,
        radius: float,
        direction: Vec2Like | AngleOrDegrees | None = None,
        **kw: Unpack[DrawingKw],
    ):
        c = Vec2(x, y)

        match direction:
            case None:
                direction = Vec2(1, 0)
            case Angle() | SupportsFloat():
                direction = Angle(degrees=direction).direction()
            case _:
                direction = Vec2(direction)

        d = direction.scale(radius)
        d_n = d.normal()

        s0, e0 = c + d, c - d
        s1, e1 = c + d_n, c - d_n

        with self.draw_context(kw) as (ctx, _):
            ctx.line_segment(s0.x, s0.y, e0.x, e0.y)
            ctx.line_segment(s1.x, s1.y, e1.x, e1.y)

    def draw_grid(
        self,
        center: Vec2Like,
        spacing: float,
        *,
        extents: BBox2 | None = None,
        **kw: Unpack[DrawingKw],
    ):
        """Draws a finite or infinite grid.

        If extents is provided, the grid will over cover the specified bounding box. If unspecified, the grid will
        cover the entire image.

        TODO: This is currently kind of weird in how it handles different transforms. Transform is only applied to the
        center and spacing of the grid, any rotation, skew, etc. will be ignored.
        """
        opts = _DrawingOptions.create(kw)

        full_extents = BBox2((0, 0), (self.width, self.height))

        if not opts.transform_is_identity:
            center = opts.transform.map_point(center)
            spacing = opts.transform.map_radius(spacing)

        if extents is None:
            extents = full_extents
        else:
            extents = BBox2(
                full_extents.constrain_point(extents.start),
                full_extents.constrain_point(extents.end),
            )

        thickness = opts.thickness_0 + opts.outline_thickness_0
        outer_extents = extents.grow(thickness, thickness)

        center = Vec2(center)
        cell_size = Vec2(spacing, spacing)

        def snap_grid_bottom_right(point):
            p1 = point - center  # offset by grid center
            p2 = Vec2(p1.x % spacing, p1.y % spacing)  # difference between p1 and the nearest top-left grid line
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

        self._finish_path(opts, use_inverses=False)

    def path_arrow(self, start: Vec2Like, end: Vec2Like, arm_length: float, transform_inv: Matrix3):
        ctx = self.context
        start = Vec2(start)
        end = Vec2(end)
        arm_length = transform_inv.map_radius(arm_length)

        direction = (end - start).normalize()
        arm = direction.scale(arm_length)
        left_arm = end + arm.rotate(-135)
        right_arm = end + arm.rotate(135)

        ctx.move_to(*start)
        ctx.line_to(*end)
        ctx.move_to(*left_arm)
        ctx.line_to(*end)
        ctx.line_to(*right_arm)

        return start, end

    def draw_arrow(
        self,
        start: Vec2Like,
        end: Vec2Like,
        # TODO: Arm length is currently transform-dependent
        arm_length: float,
        **kw: Unpack[DrawingKw],
    ):
        with self.draw_context(kw) as (_, opts):
            self.path_arrow(start=start, end=end, arm_length=arm_length, transform_inv=opts.transform_inv)

    def draw_reticle(
        self,
        x: float,
        y: float,
        radius: float,
        direction: Vec2Like | AngleOrDegrees,
        *,
        feature_size: float = 5,
        **kw: Unpack[DrawingKw],
    ):
        position = Vec2(x, y)

        if not isinstance(direction, Angle | SupportsFloat):
            direction = Vec2(direction).angle()
        else:
            direction = Angle(degrees=direction)

        # TODO: Use angle.direction?
        m_r = Matrix3.create_rotation(direction)
        v_xnorm = m_r @ Vec2(1, 0)
        v_ynorm = m_r @ Vec2(0, 1)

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

        with self.draw_context(kw) as (ctx, opts):
            radius_px = opts.transform.map_radius(radius)
            arrow_arm_length = min(radius_px, feature_size * 1.25)
            feature_size1 = opts.transform_inv.map_radius(feature_size)
            p1 = min(radius, feature_size1)
            p2 = min(radius / 2 + 2, feature_size1 * 3)
            p3 = min(radius, radius - feature_size1)
            p4 = min(radius * 1.5, radius + feature_size1)
            p5 = min(radius * 2, radius + feature_size1 * 2)

            ctx.translate(*position)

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
            self.path_arrow(v_as, v_ae, arm_length=arrow_arm_length, transform_inv=opts.transform_inv)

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

        xs: Float64Array = x + np.interp(np.arange(len(histogram)), [0, num_buckets], [0, w])
        heights = cast(Float64Array, np.interp(histogram.flat, [minima, maxima], [0, h]))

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
    outline_alpha: float
    outline_thickness: float
    transform: Matrix3 | None


@dataclass
class _DrawingOptions:
    fill_color: Color | None
    stroke_color: Color | None
    thickness: float
    thickness_0: float
    outline_color: Color | None
    outline_thickness: float
    outline_thickness_0: float
    transform: Matrix3
    transform_inv: Matrix3
    transform_is_identity: bool

    @classmethod
    def create(cls, opts: _DrawingOptions | DrawingKw) -> _DrawingOptions:
        if isinstance(opts, _DrawingOptions):
            return opts

        fill_color = _color_with_alpha(
            color=opts.get("fill_color", None),
            alpha=opts.get("fill_alpha", 1),
        )
        stroke_color = _color_with_alpha(
            color=opts.get("stroke_color", None),
            alpha=opts.get("stroke_alpha", 1),
        )
        outline_color = _color_with_alpha(
            opts.get("outline_color", None),
            opts.get("outline_alpha", 1),
        )

        transform = opts.get("transform")

        if transform is None:
            transform = transform_inv = Matrix3.create_identity()
            transform_is_identity = True
        else:
            transform_inv = transform.inverse()
            transform_is_identity = transform.is_identity()

        thickness_0 = opts.get("thickness", 0)
        outline_thickness_0 = opts.get("outline_thickness", 0)

        if not transform_is_identity:
            thickness = transform_inv.map_radius(thickness_0)
            outline_thickness = transform_inv.map_radius(outline_thickness_0)
        else:
            thickness = thickness_0
            outline_thickness = outline_thickness_0

        return cls(
            fill_color=fill_color,
            stroke_color=stroke_color,
            outline_color=outline_color,
            thickness=thickness,
            outline_thickness=outline_thickness,
            transform=transform,
            transform_inv=transform_inv,
            transform_is_identity=transform.is_identity(),
            thickness_0=thickness_0,
            outline_thickness_0=outline_thickness_0,
        )

    def apply_common(self, ctx: CanvasRenderingContext2D):
        ctx.line_cap = "round"
        ctx.line_join = "round"

    def apply_transform(self, ctx: CanvasRenderingContext2D):
        if self.transform_is_identity:
            return
        ctx.transform(*self.transform.to_affine())

    def apply_outline(self, ctx: CanvasRenderingContext2D, *, use_inverses: bool = True) -> bool:
        color = self.outline_color
        thickness = self.thickness if use_inverses else self.thickness_0
        outline_thickness = self.outline_thickness if use_inverses else self.outline_thickness_0

        if color is None or outline_thickness <= 0:
            return False

        ctx.stroke_style = color
        ctx.line_width = thickness * 1.5 + outline_thickness
        return True

    def apply_stroke(self, ctx: CanvasRenderingContext2D, *, use_inverses: bool = True) -> bool:
        color = self.stroke_color
        thickness = self.thickness if use_inverses else self.thickness_0

        if color is None or thickness <= 0:
            return False

        ctx.stroke_style = color
        ctx.line_width = thickness
        return True

    def apply_fill(self, ctx: CanvasRenderingContext2D) -> bool:
        if self.fill_color is None:
            return False

        ctx.fill_style = self.fill_color
        return True


def _color_with_alpha(color, alpha) -> Color | None:
    if color is None or color is ...:
        return None
    if alpha in {1, ...}:
        return color

    color = ensure_color4f(color)
    color = (*color[:3], color[3] * alpha)
    return color
