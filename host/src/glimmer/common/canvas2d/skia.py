# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Basic, incomplete implementation of Canvas2D using Skia.

See:
- https://skia.org/docs/
- https://skia.org/docs/user/api/
- https://github.com/samizdatco/skia-canvas
"""

from __future__ import annotations

from os import PathLike, fspath
from pathlib import Path
from typing import Self, override

import numpy
import skia

from ._internals import Canvas2DState, FontInfo
from .types import FillRule, GlobalCompositeOperation, ICanvas, ICanvasRenderingContext2D, IImageBitmap


class SkiaImageBitmap(IImageBitmap):
    def __init__(self, src: skia.Image | IImageBitmap | numpy.ndarray):
        super().__init__()

        if isinstance(src, numpy.ndarray):
            src = _ndarray_to_skia_image(src)
        elif isinstance(src, SkiaImageBitmap):
            src = src.skia_image
        elif isinstance(src, skia.Image):
            pass
        elif hasattr(src, "as_array"):
            src = _ndarray_to_skia_image(src.as_array())
        else:
            msg = "src must be either an ImageBitmap, a skia.Image, or a numpy.ndarray, got {src!r}"
            raise TypeError(msg)

        self.skia_image: skia.Image = src
        self.width = self.skia_image.width()
        self.height = self.skia_image.height()

    @override
    def as_array(self) -> numpy.ndarray:
        return self.skia_image.toarray()

    @override
    def as_bytes(self) -> bytes:
        return self.skia_image.tobytes()

    @override
    def as_jpeg(self, quality: int = 80) -> bytes:
        data = self.skia_image.encodeToData(encodedImageFormat=skia.kJPEG, quality=quality)
        return bytes(data.data())

    @override
    def as_png(self) -> bytes:
        data = self.skia_image.encodeToData(encodedImageFormat=skia.kPNG, quality=100)
        return bytes(data.data())

    @override
    def save(self, filename: PathLike | str):
        self.skia_image.save(fspath(filename), skia.kPNG)

    @override
    @classmethod
    def load(cls, filename: str | PathLike) -> Self:
        with Path(filename).open("rb") as fp:
            skia_image = skia.Image.open(fp)
        return cls(skia_image)


def _ndarray_to_skia_image(src: numpy.ndarray, *, copy: bool = True):
    if len(src.shape) != 3:
        msg = f"expected an array of [y, x, pixel], got {src.shape}"
        raise ValueError(msg)

    bpp = src.shape[2]

    # Assume grayscale image
    if bpp == 1:
        return skia.Image.fromarray(
            src,
            colorType=skia.ColorType.kRGBA_8888_ColorType,
            alphaType=skia.AlphaType.kOpaque_AlphaType,
            copy=copy,
        )

    # Assume RGB
    if bpp == 3:
        # Skia doesn't have native support for 24-bit images like this, so convert it.
        rgba = numpy.full(shape=[src.shape[0], src.shape[1], 4], fill_value=255, dtype=numpy.uint8)
        rgba[:, :, :3] = src
        return skia.Image.fromarray(
            rgba,
            colorType=skia.ColorType.kRGBA_8888_ColorType,
            alphaType=skia.AlphaType.kOpaque_AlphaType,
            copy=copy,
        )

    # Assume RGBA
    if bpp == 4:
        return skia.Image.fromarray(
            src,
            colorType=skia.ColorType.kRGBA_8888_ColorType,
            alphaType=skia.AlphaType.kOpaque_AlphaType,
            copy=copy,
        )

    msg = f"Unable to convert {src} to skia Image, unknown format or channel layout"
    raise ValueError(msg)


class SkiaCanvas(ICanvas):
    def __init__(
        self,
        width: int,
        height: int,
    ):
        super().__init__()
        self.skia_surface = skia.Surface(width, height)
        self.width = width
        self.height = height

    @classmethod
    def from_image(cls, src: IImageBitmap | numpy.ndarray):
        if not isinstance(src, SkiaImageBitmap):
            src = SkiaImageBitmap(src)

        canvas = cls(src.width, src.height)
        # Note: there is probably a faster way to do this, but this is the easiest.
        canvas.get_context().draw_image(src)

        return canvas

    @override
    def get_context(self) -> SkiaCanvasRenderingContext2D:
        return SkiaCanvasRenderingContext2D(self)

    @override
    def get_snapshot(self) -> SkiaImageBitmap:
        return SkiaImageBitmap(self.skia_surface.makeImageSnapshot())


class SkiaCanvasRenderingContext2D(ICanvasRenderingContext2D):
    def __init__(self, canvas: SkiaCanvas):
        super().__init__()
        self.canvas = canvas
        self._skcanvas = canvas.skia_surface.getCanvas()

        self._state_stack: list[Canvas2DState] = []
        self._path: skia.Path | None = None
        self._font: skia.Font | None = None

    # Internals

    def _color_with_global_alpha(self, value):
        color = skia.Color4f(value)
        color.fA = color.fA * self.global_alpha
        return color

    def _make_fill_paint(
        self,
    ) -> skia.Paint:
        paint = skia.Paint(
            Color=self._color_with_global_alpha(self.fill_style),
            Style=skia.Paint.kFill_Style,
            AntiAlias=True,
        )
        paint.setBlendMode(_blendmode_from_global_composite_operation(self.global_composite_operation))
        return paint

    def _make_stroke_paint(
        self,
    ) -> skia.Paint:
        paint = skia.Paint(
            Color=self._color_with_global_alpha(self.stroke_style),
            Style=skia.Paint.kStroke_Style,
            AntiAlias=True,
            StrokeWidth=self.line_width,
        )

        if self.line_dash:
            paint.setPathEffect(skia.DashPathEffect.Make(self.line_dash, self.line_dash_offset))

        paint.setBlendMode(_blendmode_from_global_composite_operation(self.global_composite_operation))
        return paint

    def _make_paragraph(self, text: str):
        font_info = FontInfo.from_css(self.font)
        weight = dict(
            normal=skia.FontStyle.Weight.kNormal_Weight,
            bold=skia.FontStyle.Weight.kBold_Weight,
        ).get(font_info.weight, skia.FontStyle.Weight.kNormal_Weight)
        slant = dict(
            normal=skia.FontStyle.Slant.kUpright_Slant,
            italic=skia.FontStyle.Slant.kItalic_Slant,
            oblique=skia.FontStyle.Slant.kOblique_Slant,
        ).get(font_info.style, skia.FontStyle.Slant.kUpright_Slant)
        font_style = skia.FontStyle(weight, skia.FontStyle.Width.kNormal_Width, slant)

        fontmgr = skia.FontMgr()

        font_collection = skia.textlayout.FontCollection()
        font_collection.setDefaultFontManager(fontmgr)

        text_style = skia.textlayout.TextStyle()
        text_style.setFontFamilies([font_info.family, "san-serif"])
        text_style.setForegroundColor(self._make_fill_paint())
        text_style.setFontSize(font_info.size)
        text_style.setFontStyle(font_style)

        paragraph_style = skia.textlayout.ParagraphStyle()
        paragraph_style.setTextStyle(text_style)
        paragraph_style.setTextAlign(skia.textlayout.TextAlign.kStart)

        skia_unicode = skia.Unicodes.ICU.Make()

        paragraph_builder = skia.textlayout.ParagraphBuilder.make(paragraph_style, font_collection, skia_unicode)
        paragraph_builder.addText(text)
        paragraph = paragraph_builder.Build()

        paragraph.layout(self.canvas.width)

        return paragraph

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
        paragraph = self._make_paragraph(text)
        paragraph.paint(self._skcanvas, x, y)

    @override
    def stroke_text(self, text: str, x: float, y: float):
        raise NotImplementedError

    @override
    def measure_text(self, text: str):
        raise NotImplementedError

    # Paths

    def _ensure_path(self) -> skia.Path:
        if not self._path:
            self._path = skia.Path()
        return self._path

    @override
    def begin_path(self):
        self._path = skia.Path()

    @override
    def close_path(self):
        assert self._path
        self._path.close()

    @override
    def move_to(self, x: float, y: float):
        self._ensure_path().moveTo(x, y)

    @override
    def line_to(self, x: float, y: float):
        self._ensure_path().lineTo(x, y)

    @override
    def line_segment(self, x1: float, y1: float, x2: float, y2: float):
        path = self._ensure_path()
        path.moveTo(x1, y1)
        path.lineTo(x2, y2)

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
        self._ensure_path().addPoly(points, close=True)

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
        self._ensure_path().addCircle(
            x, y, radius, skia.PathDirection.kCCW if counterclockwise else skia.PathDirection.kCW
        )

    @override
    def rect(self, x: float, y: float, width: float, height: float):
        self._ensure_path().addRect(skia.Rect.MakeXYWH(x, y, width, height))

    @override
    def round_rect(self, x: float, y: float, width: float, height: float, radii: float | tuple[float, float]):
        self._ensure_path().addRoundRect(skia.Rect.MakeXYWH(x, y, width, height), radii)

    # Drawing paths

    @override
    def fill(self, *, fill_rule: FillRule = "nonzero", path: skia.Path | None = None):
        path_: skia.Path = path or self._ensure_path()

        if fill_rule == "evenodd":
            path_.setFillType(skia.PathFillType.kEvenOdd)

        self._skcanvas.drawPath(path_, self._make_fill_paint())

    @override
    def stroke(self, path: skia.Path | None = None):
        self._skcanvas.drawPath(self._ensure_path(), self._make_stroke_paint())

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
        # parameters are in column-major order.
        mat = skia.Matrix()
        mat.setAffine([a, b, c, d, e, f])
        self._skcanvas.concat(mat)

    @override
    def set_transform(self, a: float, b: float, c: float, d: float, e: float, f: float):
        mat = skia.Matrix()
        mat.setAffine([a, b, c, d, e, f])
        self._skcanvas.setMatrix(mat)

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
        image: ICanvas | IImageBitmap | numpy.ndarray,
        *,
        dx: float = 0,
        dy: float = 0,
        sx: float | None = None,
        sy: float | None = None,
        dwidth: float | None = None,
        dheight: float | None = None,
        swidth: float | None = None,
        sheight: float | None = None,
    ):
        # Duck-typing Canvas since it's a protocol.
        if hasattr(image, "get_snapshot"):
            image = image.get_snapshot()  # type: ignore

        if not isinstance(image, SkiaImageBitmap):
            image = SkiaImageBitmap(image)

        skia_image = image.skia_image
        w = skia_image.width()
        h = skia_image.height()

        srect = skia.Rect.MakeXYWH(sx or 0, sy or 0, swidth or w, sheight or h)
        drect = skia.Rect.MakeXYWH(dx, dy, dwidth or w, dheight or h)

        self._skcanvas.drawImageRect(
            image=skia_image,
            src=srect,
            dst=drect,
        )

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


def _blendmode_from_global_composite_operation(operation: GlobalCompositeOperation):
    match operation:
        case "source-over":
            return skia.BlendMode.kSrcOver
        case "source-in":
            return skia.BlendMode.kSrcIn
        case "source-out":
            return skia.BlendMode.kSrcOut
        case "source-atop":
            return skia.BlendMode.kSrcATop
        case "destination-over":
            return skia.BlendMode.kDstOver
        case "destination-in":
            return skia.BlendMode.kDstIn
        case "destination-out":
            return skia.BlendMode.kDstOut
        case "destination-atop":
            return skia.BlendMode.kDstATop
        case "lighter":
            return skia.BlendMode.kPlus
        case "copy":
            return skia.BlendMode.kSrc
        case "xor":
            return skia.BlendMode.kXor
        case "multiply":
            return skia.BlendMode.kMultiply
        case "screen":
            return skia.BlendMode.kScreen
        case "overlay":
            return skia.BlendMode.kOverlay
        case "darken":
            return skia.BlendMode.kDarken
        case "lighten":
            return skia.BlendMode.kLighten
        case "color-dodge":
            return skia.BlendMode.kColorDodge
        case "color-burn":
            return skia.BlendMode.kColorBurn
        case "hard-light":
            return skia.BlendMode.kHardLight
        case "soft-light":
            return skia.BlendMode.kSoftLight
        case "difference":
            return skia.BlendMode.kDifference
        case "exclusion":
            return skia.BlendMode.kExclusion
        case "hue":
            return skia.BlendMode.kHue
        case "saturation":
            return skia.BlendMode.kSaturation
        case "color":
            return skia.BlendMode.kColor
        case "luminosity":
            return skia.BlendMode.kLuminosity
