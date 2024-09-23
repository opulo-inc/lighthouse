# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Basic, incomplete, implementation of the CanvasRenderingContext2D browser API.

The goals for this are:
- Simplify working with the underlying graphics API (Skia).
- Make it easier to swap out the underlying graphics API if needed.
- Make it easier for code that uses this to be ported elsewhere.

I've only implemented the bare necessities needed for Glimmer, so there's plenty of functionality that does not work.

See:
- https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D
"""

from __future__ import annotations

import dataclasses
from collections.abc import Sequence
from types import SimpleNamespace
from typing import Literal

import skia

type Color = int | tuple[float, float, float, float]
type LineDash = None | Sequence[float | int]
type FillRule = Literal["nonzero"] | Literal["evenodd"]


@dataclasses.dataclass
class _Canvas2DState:
    line_width: int | float = 1.0
    line_cap = "butt"
    line_join = "miter"
    miter_limit = 10
    line_dash: LineDash = None
    line_dash_offset: int | float = 0
    font = "10px sans-serif"
    fill_style: Color = (0, 0, 0, 1)
    stroke_style: Color = (0, 0, 0, 1)


class CanvasRenderingContext2D:
    def __init__(self, canvas: Canvas):
        super().__init__()
        self.canvas = canvas
        self.skia_canvas = canvas.skia_surface.getCanvas()

        self._state = _Canvas2DState()
        self._state_stack = []
        self._path: skia.Path | None = None
        self._font: skia.Font | None = None

    # Internals

    def _make_fill_paint(
        self,
    ) -> skia.Paint:
        return skia.Paint(
            Color=skia.Color4f(self._state.fill_style),
            Style=skia.Paint.kFill_Style,
            AntiAlias=True,
        )

    def _make_stroke_paint(
        self,
    ) -> skia.Paint:
        paint = skia.Paint(
            Color=skia.Color4f(self._state.fill_style),
            Style=skia.Paint.kStroke_Style,
            AntiAlias=True,
            StrokeWidth=self._state.line_width,
        )

        if self._state.line_dash:
            paint.setPathEffect(skia.DashPathEffect.Make(self._state.line_dash, self._state.line_dash_offset))

        return paint

    def _make_font(self, value) -> skia.Font:
        style_settings = _parse_css_font(value)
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

    def clear_rect(self, x: float, y: float, width: float, height: float):
        """Sets all pixels in the rectangle defined by starting point (x, y) and size (width, height) to transparent
        black, erasing any previously drawn content.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/clearRect
        """
        paint = skia.Paint(Color=skia.Color4f(0, 0, 0, 0), Style=skia.Paint.kFill_Style, BlendMode=skia.BlendMode.kSrc)
        self.skia_canvas.drawRect(skia.Rect.MakeXYWH(x, y, width, height), paint)

    def fill_rect(self, x: float, y: float, width: float, height: float):
        """Draws a filled rectangle at (x, y) position whose size is determined by width and height, using the current
        fill style.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/fillRect
        """
        self.skia_canvas.drawRect(skia.Rect.MakeXYWH(x, y, width, height), self._make_fill_paint())

    def stroke_rect(self, x: float, y: float, width: float, height: float):
        """Paints a rectangle at (x, y) position whose size is determined by width and height, using the current
        stroke style.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/strokeRect
        """
        self.skia_canvas.drawRect(skia.Rect.MakeXYWH(x, y, width, height), self._make_stroke_paint())

    # Drawing text

    def fill_text(self, text: str, x: float, y: float):
        """Draws (fills) a given text at the given (x, y) position.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/fillText
        """
        if not self._font:
            self.font = "16px Arial"
        assert self._font
        self.skia_canvas.drawString(text, x, y, self._font, self._make_fill_paint())

    def stroke_text(self, text: str, x: float, y: float):
        raise NotImplementedError

    def measure_text(self, text: str):
        raise NotImplementedError

    # Line styles

    @property
    def line_width(self) -> float:
        """Width of lines. Default 1.0.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/lineWidth
        """
        return self._state.line_width

    @line_width.setter
    def line_width(self, value: float):
        self._state.line_width = value

    def get_line_dash(self) -> LineDash:
        """Returns the current line dash pattern array containing an even number of non-negative numbers.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/getLineDash
        """
        return self._state.line_dash

    def set_line_dash(self, value: LineDash):
        """Sets the current line dash pattern.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/setLineDash
        """
        self._state.line_dash = value

    # Text styles

    @property
    def font(self) -> str:
        return self._state.font

    @font.setter
    def font(self, value: str):
        self._state.font = value
        self._font = self._make_font(value)

    # Fill and stroke styles

    @property
    def fill_style(self) -> Color:
        """Color or style to use inside shapes. Default (0, 0, 0, 1) (black).

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/fillStyle
        """
        return self._state.fill_style

    @fill_style.setter
    def fill_style(self, value: Color):
        self._state.fill_style = value

    @property
    def stroke_style(self) -> Color:
        """Color or style to use for the lines around shapes. Default (0, 0, 0, 1) (black).

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/fillStyle
        """
        return self._state.fill_style

    @stroke_style.setter
    def stroke_style(self, value: Color):
        self._state.fill_style = value

    # Gradients and patterns

    # Shadows

    # Paths

    def begin_path(self):
        """Starts a new path by emptying the list of sub-paths. Call this method when you want to create a new path.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/beginPath
        """
        self._path = skia.Path()

    def close_path(self):
        """Causes the point of the pen to move back to the start of the current sub-path. It tries to draw a straight
        line from the current point to the start. If the shape has already been closed or has only one point, this
        function does nothing.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/closePath
        """
        assert self._path
        self._path.close()

    def move_to(self, x: float, y: float):
        """Moves the starting point of a new sub-path to the (x, y) coordinates.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/moveTo"""
        assert self._path
        self._path.moveTo(x, y)

    def line_to(self, x: float, y: float):
        """Connects the last point in the current sub-path to the specified (x, y) coordinates with a straight line.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/moveTo"""
        assert self._path
        self._path.lineTo(x, y)

    def line_segment(self, x1: float, y1: float, x2: float, y2: float):
        """Shortcut for `moveTo(x1, y1), lineTo(x2, y2)`. (non-standard)"""
        assert self._path
        self._path.moveTo(x1, y1)
        self._path.lineTo(x2, y2)

    def bezier_curve_to(self, cp1x: float, cp1y: float, cp2x: float, cp2y: float, x: float, y: float):
        """Adds a cubic Bézier curve to the current path.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/bezierCurveTo"""
        raise NotImplementedError

    def quadratic_curve_to(self, cpx: float, cpy: float, x: float, y: float):
        """Adds a quadratic Bézier curve to the current path

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/quadradicCurveTo"""
        raise NotImplementedError

    def arc(self, x: float, y: float, radius: float, start: float, end: float, *, counterclockwise: bool = False):
        """Adds a circular arc to the current path.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/arc"""
        raise NotImplementedError

    def arc_to(self, x1: float, y1: float, x2: float, y2: float, radius: float):
        """Adds an arc to the current path with the given control points and radius, connected to the previous point
        by a straight line.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/arcTo"""
        raise NotImplementedError

    def polygon(self, *points: tuple[float, float]):
        """Adds a polygon defined by a sequence of points to the current path. (non-standard)"""
        assert self._path
        self._path.addPoly(points, close=True)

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
        """Adds an elliptical arc to the current path.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/ellipse
        """
        raise NotImplementedError

    def circle(self, x: float, y: float, radius: float, *, counterclockwise: bool = False):
        """Adds a circle to the current path. (non-standard)"""
        assert self._path
        self._path.addCircle(x, y, radius, skia.PathDirection.kCCW if counterclockwise else skia.PathDirection.kCW)

    def rect(self, x: float, y: float, width: float, height: float):
        """Creates a path for a rectangle at position (x, y) with a size that is determined by width and height.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/rect
        """
        assert self._path
        self._path.addRect(skia.Rect.MakeXYWH(x, y, width, height))

    def round_rect(self, x: float, y: float, width: float, height: float, radii: float | tuple[float, float]):
        """Creates a path for a rounded rectangle with a specified position, width, height, and corner radii.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/roundRect
        """
        assert self._path
        self._path.addRoundRect(skia.Rect.MakeXYWH(x, y, width, height), radii)

    # Drawing paths

    def fill(self, *, fill_rule: FillRule = "nonzero", path: skia.Path | None = None):
        """Fills the current sub-paths with the current fill style.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/fill
        """
        if path is None:
            path = self._path

        assert path

        if fill_rule == "evenodd":
            path.setFillType(skia.PathFillType.kEvenOdd)

        self.skia_canvas.drawPath(path, self._make_fill_paint())

    def stroke(self, path: skia.Path | None = None):
        """Strokes the current sub-paths with the current stroke style..

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/stroke
        """
        if path is None:
            path = self._path

        assert path

        self.skia_canvas.drawPath(path, self._make_stroke_paint())

    # Transformations

    def get_transform(self) -> skia.Matrix:
        """Retrieves the current transformation matrix being applied to the context.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/getTransform
        """
        return self.skia_canvas.getTotalMatrix()

    def rotate(self, angle: float):
        """Adds a rotation to the transformation matrix. The angle argument represents a clockwise rotation angle and
        is expressed in radians.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/rotate
        """
        self.skia_canvas.rotate(angle)

    def scale(self, x: float, y: float):
        """Adds a scaling transformation to the canvas units by x horizontally and by y vertically.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/scale
        """
        self.skia_canvas.scale(x, y)

    def translate(self, x: float, y: float):
        """Adds a translation transformation by moving the canvas and its origin x horizontally and y vertically on
        the grid.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/translate
        """
        self.skia_canvas.translate(x, y)

    def transform(self, a: float, b: float, c: float, d: float, e: float, f: float):
        raise NotImplementedError

    def reset_transform(self):
        """Resets the current transform by the identity matrix.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/resetTransform
        """
        self.skia_canvas.resetMatrix()

    def set_camera(self, cx: float, cy: float, width: float, height: float):
        """Sets the transform based on a virtual camera, so that the viewport into the scene contains the given
        rectangle described by the center (x, y) and the given width and height. (non-standard)
        """
        self.skia_canvas.setMatrix(
            skia.Matrix.MakeRectToRect(
                skia.Rect.MakeXYWH(cx + (-width / 2), cy + (-height / 2), width, height),
                skia.Rect.MakeXYWH(0, 0, self.canvas.width, self.canvas.height),
                skia.Matrix.ScaleToFit.kCenter_ScaleToFit,
            ),
        )

    # Compositing

    # Drawing images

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
        """Draws the specified image.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/drawImage
        """
        raise NotImplementedError

    # State

    def save(self):
        """Saves the current drawing style state using a stack so you can revert any change you make to it using
        `restore()`.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/save
        """
        self._state_stack.append(dataclasses.replace(self._state))
        self.skia_canvas.save()

    def restore(self):
        """Restores the drawing style state to the last element on the 'state stack' saved by `save()`.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/restore
        """
        self._state = self._state_stack.pop(0)
        self.skia_canvas.restore()

    def reset(self):
        """Resets the rendering context, including the backing buffer, the drawing state stack, path, and styles.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/reset
        """
        raise NotImplementedError()


class Canvas:
    def __init__(self, width: int, height: int):
        super().__init__()
        self.skia_surface = skia.Surface(width, height)
        self.width = width
        self.height = height

    def get_context(self):
        return CanvasRenderingContext2D(self)

    def as_image(self) -> skia.Image:
        return self.skia_surface.makeImageSnapshot()

    def as_jpeg(self, quality: int = 80) -> bytes:
        data = self.as_image().encodeToData(encodedImageFormat=skia.kJPEG, quality=quality)
        return bytes(data.data())

    def save(self, filename: str):
        return self.as_image().save(filename, skia.kPNG)


def _parse_css_font(value: str):
    """Extremely limited implementation of parsing css font style rules.
    Supported formats:
    - `10px Arial`                         font-size font-family
    - `10px Times New Roman`               font-size font-family
    - `10px "Times New Roman"`             font-size font-family
    - `bold 10px Arial`                    font-weight font-size font-family
    - `italic 10px Arial`                  font-style font-size font-family
    - `italic bold 10px Arial`             font-style font-weight font-size font-family

    See:
    - https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/font
    - https://developer.mozilla.org/en-US/docs/Web/CSS/font
    """
    parts = value.split(" ")

    font_style = "normal"
    font_weight = "normal"
    font_size = None
    font_family = None

    for index, part in enumerate(parts):
        match part:
            case "italic" | "oblique" | "normal":
                font_style = part
                continue
            case "light" | "bold":
                font_weight = part
                continue
            case str():
                if part.endswith("px"):
                    font_size = part
                    font_family = " ".join(parts[index + 1 :])
                break

    if font_size:
        try:
            font_size = float(font_size[:-2])
        except ValueError:
            font_size = 16

    if font_size is None:
        font_size = 16

    return SimpleNamespace(style=font_style, weight=font_weight, family=font_family, size=font_size)
