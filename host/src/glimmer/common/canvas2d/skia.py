# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Basic, incomplete implementation of Canvas2D using Skia.
"""

from __future__ import annotations

from typing import override

import skia

from ._internals import Canvas2DState, FontInfo
from .types import Canvas, CanvasRenderingContext2D, FillRule


class SkiaCanvas(Canvas):
    def __init__(self, width: int, height: int):
        super().__init__()
        self.skia_surface = skia.Surface(width, height)
        self.width = width
        self.height = height

    @override
    def get_context(self) -> SkiaCanvasRenderingContext2D:
        return SkiaCanvasRenderingContext2D(self)

    def _as_image(self) -> skia.Image:
        return self.skia_surface.makeImageSnapshot()

    @override
    def as_jpeg(self, quality: int = 80) -> bytes:
        data = self._as_image().encodeToData(encodedImageFormat=skia.kJPEG, quality=quality)
        return bytes(data.data())

    @override
    def as_png(self) -> bytes:
        data = self._as_image().encodeToData(encodedImageFormat=skia.kPNG)
        return bytes(data.data())

    @override
    def save(self, filename: str):
        return self._as_image().save(filename, skia.kPNG)


class SkiaCanvasRenderingContext2D(CanvasRenderingContext2D):
    def __init__(self, canvas: SkiaCanvas):
        super().__init__()
        self.canvas = canvas
        self._skcanvas = canvas.skia_surface.getCanvas()

        self._state_stack: list[Canvas2DState] = []
        self._path: skia.Path | None = None
        self._font: skia.Font | None = None

    # Internals

    def _make_fill_paint(
        self,
    ) -> skia.Paint:
        return skia.Paint(
            Color=skia.Color4f(self.fill_style),
            Style=skia.Paint.kFill_Style,
            AntiAlias=True,
        )

    def _make_stroke_paint(
        self,
    ) -> skia.Paint:
        paint = skia.Paint(
            Color=skia.Color4f(self.fill_style),
            Style=skia.Paint.kStroke_Style,
            AntiAlias=True,
            StrokeWidth=self.line_width,
        )

        if self.line_dash:
            paint.setPathEffect(skia.DashPathEffect.Make(self.line_dash, self.line_dash_offset))

        return paint

    def _make_font(self) -> skia.Font:
        style_settings = FontInfo.from_css(self.font)
        weight = dict(
            normal=skia.FontStyle.Weight.kNormal_Weight,
            bold=skia.FontStyle.Weight.kBold_Weight,
        ).get(style_settings.weight, skia.FontStyle.Weight.kNormal_Weight)
        slant = dict(
            normal=skia.FontStyle.Slant.kUpright_Slant,
            italic=skia.FontStyle.Slant.kItalic_Slant,
            oblique=skia.FontStyle.Slant.kOblique_Slant,
        ).get(style_settings.style, skia.FontStyle.Slant.kUpright_Slant)

        font_style = skia.FontStyle(weight, skia.FontStyle.Width.kNormal_Width, slant)
        typeface = skia.Typeface.MakeFromName(style_settings.family, font_style)
        font = skia.Font(typeface, style_settings.size)
        return font

    # Drawing rectangles

    @override
    def clear_rect(self, x: float, y: float, width: float, height: float):
        paint = skia.Paint(Color=skia.Color4f(0, 0, 0, 0), Style=skia.Paint.kFill_Style, BlendMode=skia.BlendMode.kSrc)
        self._skcanvas.drawRect(skia.Rect.MakeXYWH(x, y, width, height), paint)

    @override
    def fill_rect(self, x: float, y: float, width: float, height: float):
        self._skcanvas.drawRect(skia.Rect.MakeXYWH(x, y, width, height), self._make_fill_paint())

    @override
    def stroke_rect(self, x: float, y: float, width: float, height: float):
        self._skcanvas.drawRect(skia.Rect.MakeXYWH(x, y, width, height), self._make_stroke_paint())

    # Drawing text

    @override
    def fill_text(self, text: str, x: float, y: float):
        font = self._make_font()
        self._skcanvas.drawString(text, x, y, font, self._make_fill_paint())

    @override
    def stroke_text(self, text: str, x: float, y: float):
        raise NotImplementedError

    @override
    def measure_text(self, text: str):
        raise NotImplementedError

    # Paths

    @override
    def begin_path(self):
        self._path = skia.Path()

    @override
    def close_path(self):
        assert self._path
        self._path.close()

    @override
    def move_to(self, x: float, y: float):
        assert self._path
        self._path.moveTo(x, y)

    @override
    def line_to(self, x: float, y: float):
        assert self._path
        self._path.lineTo(x, y)

    @override
    def line_segment(self, x1: float, y1: float, x2: float, y2: float):
        assert self._path
        self._path.moveTo(x1, y1)
        self._path.lineTo(x2, y2)

    @override
    def bezier_curve_to(self, cp1x: float, cp1y: float, cp2x: float, cp2y: float, x: float, y: float):
        raise NotImplementedError

    @override
    def quadratic_curve_to(self, cpx: float, cpy: float, x: float, y: float):
        raise NotImplementedError

    @override
    def arc(self, x: float, y: float, radius: float, start: float, end: float, *, counterclockwise: bool = False):
        raise NotImplementedError

    @override
    def arc_to(self, x1: float, y1: float, x2: float, y2: float, radius: float):
        raise NotImplementedError

    @override
    def polygon(self, *points: tuple[float, float]):
        assert self._path
        self._path.addPoly(points, close=True)

    @override
    def ellipse(
        self,
        x: float,
        y: float,
        radius_x: float,
        radius_y: float,
        rotation: float,
        start_angle: float,
        end_angle: float,
        *,
        counterclockwise: bool = False,
    ):
        raise NotImplementedError

    @override
    def circle(self, x: float, y: float, radius: float, *, counterclockwise: bool = False):
        assert self._path
        self._path.addCircle(x, y, radius, skia.PathDirection.kCCW if counterclockwise else skia.PathDirection.kCW)

    @override
    def rect(self, x: float, y: float, width: float, height: float):
        assert self._path
        self._path.addRect(skia.Rect.MakeXYWH(x, y, width, height))

    @override
    def round_rect(self, x: float, y: float, width: float, height: float, radii: float | tuple[float, float]):
        assert self._path
        self._path.addRoundRect(skia.Rect.MakeXYWH(x, y, width, height), radii)

    # Drawing paths

    @override
    def fill(self, *, fill_rule: FillRule = "nonzero", path: skia.Path | None = None):
        if path is None:
            path = self._path

        assert path

        if fill_rule == "evenodd":
            path.setFillType(skia.PathFillType.kEvenOdd)

        self._skcanvas.drawPath(path, self._make_fill_paint())

    @override
    def stroke(self, path: skia.Path | None = None):
        if path is None:
            path = self._path

        assert path

        self._skcanvas.drawPath(path, self._make_stroke_paint())

    # Transformations

    @override
    def get_transform(self) -> skia.Matrix:
        return self._skcanvas.getTotalMatrix()

    @override
    def rotate(self, angle: float):
        self._skcanvas.rotate(angle)

    @override
    def scale(self, x: float, y: float):
        self._skcanvas.scale(x, y)

    @override
    def translate(self, x: float, y: float):
        self._skcanvas.translate(x, y)

    @override
    def transform(self, a: float, b: float, c: float, d: float, e: float, f: float):
        raise NotImplementedError

    @override
    def reset_transform(self):
        self._skcanvas.resetMatrix()

    @override
    def set_camera(self, cx: float, cy: float, width: float, height: float):
        self._skcanvas.setMatrix(
            skia.Matrix.MakeRectToRect(
                skia.Rect.MakeXYWH(cx + (-width / 2), cy + (-height / 2), width, height),
                skia.Rect.MakeXYWH(0, 0, self.canvas.width, self.canvas.height),
                skia.Matrix.ScaleToFit.kCenter_ScaleToFit,
            ),
        )

    # Compositing

    # Drawing images

    @override
    def draw_image(
        self,
        image,
        *,
        dx: float,
        dy: float,
        sx: float | None = None,
        sy: float | None = None,
        dwidth: float | None = None,
        dheight: float | None = None,
        swidth: float | None = None,
        sheight: float | None = None,
    ):
        raise NotImplementedError

    # State

    @override
    def save(self):
        self._state_stack.append(Canvas2DState.from_context(self))
        self._skcanvas.save()

    @override
    def restore(self):
        self._state_stack.pop(0).to_context(self)
        self._skcanvas.restore()

    @override
    def reset(self):
        raise NotImplementedError()
