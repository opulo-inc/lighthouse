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

import contextlib
import importlib.resources
import math
import os
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Self, cast, override

import numpy as np
import skia

from .color import ensure_color4f
from .internals import (
    BaseImageBitmap,
    Canvas2DState,
    FontInfo,
    ImageEncodingWithToImageMixin,
    create_blank_image_data,
    default_image_quality_for_mime_type,
    ensure_image_mime_type,
)
from .types import (
    Color,
    FillRule,
    FSPathLike,
    GlobalCompositeOperation,
    ICanvas,
    ICanvasRenderingContext2D,
    IImageBitmapCreator,
    ImageData,
    ImageMIMETypeOrAlias,
    SupportsImageData,
    SupportsToImage,
    TextAlign,
    TextBaseline,
    TextMetrics,
)


class SkiaImageBitmap(BaseImageBitmap, IImageBitmapCreator):
    skia_image: skia.Image

    def __init__(self, src: SupportsImageData | ImageData | SupportsToImage | skia.Image):
        if isinstance(src, SkiaImageBitmap):
            src = src.skia_image

        if isinstance(src, SupportsImageData):
            src = src.__image_data__()

        if isinstance(src, SupportsToImage):
            src = src.to_image().__image_data__()

        if isinstance(src, np.ndarray):
            src = skia.Image.fromarray(
                src,
                colorType=skia.ColorType.kRGBA_8888_ColorType,
                alphaType=skia.AlphaType.kUnpremul_AlphaType,
                copy=True,
            )

        if not isinstance(src, skia.Image):
            msg = f"src must be either one of IHasImageData, skia.Image, np.ndarray, got {src!r}"
            raise TypeError(msg)

        src_skimg = _force_rgba(src)

        super().__init__(width=src_skimg.width(), height=src_skimg.height())
        self.skia_image = src_skimg

    @override
    def __image_data__(self) -> ImageData:
        return self.skia_image.toarray()

    @override
    def __copy__(self):
        return self.__class__(self.__image_data__())

    @override
    @classmethod
    def create(cls, width: int, height: int, fill: Color = (0, 0, 0, 1)) -> Self:
        data = create_blank_image_data(width, height, fill)
        return cls(data)

    @override
    @classmethod
    def load(cls, filename_or_bytes: FSPathLike | bytes) -> Self:
        if isinstance(filename_or_bytes, str | Path):
            img = skia.Image.open(os.fspath(filename_or_bytes))
        else:
            data = skia.Data.MakeWithCopy(filename_or_bytes)
            img = skia.Image.MakeFromEncoded(data)

        # Force colorType to RGBA, as on some platforms Skia will load images as BGRA instead.
        if img.colorType() == skia.kBGRA_8888_ColorType:
            img = img.makeRasterImage()
            img.convert(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)

        return cls(img)

    @override
    def encode(self, mime_type: ImageMIMETypeOrAlias = "image/png", quality: float | None = None) -> bytes:
        match ensure_image_mime_type(mime_type):
            case "image/jpeg":
                skia_format = skia.kJPEG
            case "image/png":
                skia_format = skia.kPNG
            case "image/webp":
                skia_format = skia.kWEBP

        if quality is None:
            quality = default_image_quality_for_mime_type(mime_type)

        quality = min(int(quality * 100), 100)

        data = self.skia_image.encodeToData(encodedImageFormat=skia_format, quality=quality)

        return bytes(data.data())


_SGRB_COLORSPACE = skia.ColorSpace.MakeSRGB()


def _force_rgba(src: skia.Image) -> skia.Image:
    # Force RGBA colortype since by default, skia-python will load images using N32 which can be BGRA on some platforms.
    #
    # See:
    # - https://github.com/kyamagu/skia-python/issues/191
    # - https://github.com/google/skia/blob/main/include/core/SkColorType.h#L58-L62
    if src.colorType() == skia.kRGBA_8888_ColorType:
        return src

    converted = src.convert(colorType=skia.kRGBA_8888_ColorType, colorSpace=_SGRB_COLORSPACE)

    if converted is None:
        msg = f"Could not convert image to RGBA_8888 colortype src.colorType={src.colorType()}"
        raise ValueError(msg)

    return converted


def _make_rgba8_image_info(width: int, height: int, alpha_type=skia.AlphaType.kPremul_AlphaType, color_space=None):
    return skia.ImageInfo.Make(
        width=width,
        height=height,
        ct=skia.ColorType.kRGBA_8888_ColorType,
        at=alpha_type,
        cs=color_space,
    )


class SkiaSVGImage(SupportsToImage):
    dom: skia.SVGDOM
    intrinsic_width: float
    intrinsic_height: float

    def __init__(self, dom: skia.SVGDOM, intrinsic_width: float = 0, intrinsic_height: float = 0):
        super().__init__()
        self.dom = dom
        self.intrinsic_width = intrinsic_width
        self.intrinsic_height = intrinsic_height

    @classmethod
    def load(
        cls,
        filename_or_bytes: FSPathLike | bytes,
        *,
        intrinsic_width: float | None = None,
        intrinsic_height: float | None = None,
    ) -> Self:
        if isinstance(filename_or_bytes, str | Path | os.PathLike):
            stream = skia.Stream.MakeFromFile(os.fspath(filename_or_bytes))
        else:
            stream = skia.MemoryStream(filename_or_bytes)

        dom = skia.SVGDOM.MakeFromStream(stream)

        if intrinsic_width is None or intrinsic_height is None:
            intrinsic_width, intrinsic_height = cast(tuple[int, int], dom.containerSize())

        # HACK: Some SVGs we work with use width=100% height=100%, which results in Skia giving us width=0, height=0.
        # These SVGs often put the "real" dimensions in the viewBox attribute. This is a gross way of getting that, but
        # it's effective for the very, very narrow case and allows us to avoid full XML parsing.
        if intrinsic_width == 0 and intrinsic_height == 0:
            if isinstance(filename_or_bytes, str | Path | os.PathLike):
                svg = Path(filename_or_bytes).read_text()
            else:
                svg = bytes(filename_or_bytes).decode("utf-8")
            match = re.search(r'viewBox="(.+?)"', svg, re.IGNORECASE)

            if match:
                with contextlib.suppress(ValueError, IndexError):
                    _, _, intrinsic_width, intrinsic_height = map(int, map(float, match[1].split(" ")))

        return cls(dom=dom, intrinsic_width=intrinsic_width, intrinsic_height=intrinsic_height)

    @override
    def to_image(self) -> SkiaImageBitmap:
        return SkiaImageBitmap(self.render_to_skia_image())

    def render(
        self,
        ctx: SkiaCanvasRenderingContext2D,
        x: float,
        y: float,
        w: float | None = None,
        h: float | None = None,
    ):
        ctx.save()
        ctx.translate(x, y)
        w = w if w is not None else self.intrinsic_width
        h = h if h is not None else self.intrinsic_height
        self.dom.setContainerSize((w, h))
        self.dom.render(ctx.skia_canvas)
        ctx.restore()

    def render_to_skia_image(self, width: int | None = None, height: int | None = None) -> skia.Image:
        width = width if width is not None else math.ceil(self.intrinsic_width)
        height = height if height is not None else math.ceil(self.intrinsic_height)
        self.dom.setContainerSize((width, height))
        surface = skia.Surface.MakeRaster(_make_rgba8_image_info(width, height))
        canvas = surface.getCanvas()
        self.dom.render(canvas)
        return surface.makeImageSnapshot()


class SkiaCanvas(ImageEncodingWithToImageMixin, ICanvas):
    def __init__(
        self,
        width: int,
        height: int,
    ):
        super().__init__()

        self.skia_surface = skia.Surface.MakeRaster(_make_rgba8_image_info(width, height))

        self.width = width
        self.height = height

    @classmethod
    def from_image(cls, src: SupportsImageData):
        if not isinstance(src, SkiaImageBitmap):
            src = SkiaImageBitmap(src)

        bitmap = src.skia_image.bitmap()
        canvas = cls(src.width, src.height)
        canvas.skia_surface.writePixels(bitmap, 0, 0)

        return canvas

    @override
    def get_context(self) -> SkiaCanvasRenderingContext2D:
        return SkiaCanvasRenderingContext2D(self)

    @override
    def to_image(self) -> SkiaImageBitmap:
        return SkiaImageBitmap(self.skia_surface.makeImageSnapshot())


class SkiaCanvasRenderingContext2D(ICanvasRenderingContext2D):
    def __init__(self, canvas: SkiaCanvas):
        super().__init__()
        self.canvas = canvas
        self.skia_canvas = canvas.skia_surface.getCanvas()
        self._state_stack: list[Canvas2DState] = []
        self._path: skia.Path | None = None

    # Internals

    def _color_with_global_alpha(self, value: Color) -> skia.Color4f:
        color4f = ensure_color4f(value)
        skia_color = skia.Color4f(color4f)
        skia_color.fA = skia_color.fA * self.global_alpha
        return skia_color

    def _create_fill_paint(
        self,
    ) -> skia.Paint:
        paint = skia.Paint(
            Color=self._color_with_global_alpha(self.fill_style),
            Style=skia.Paint.kFill_Style,
            AntiAlias=True,
        )
        paint.setBlendMode(_CompositeOpToBlendMode[self.global_composite_operation])
        return paint

    def _create_stroke_paint(
        self,
    ) -> skia.Paint:
        match self.line_cap:
            case "butt":
                cap = skia.Paint.kButt_Cap
            case "round":
                cap = skia.Paint.kRound_Cap
            case "square":
                cap = skia.Paint.kSquare_Cap
            case _:
                cap = skia.Paint.kSquare_Cap

        match self.line_join:
            case "round":
                join = skia.Paint.kRound_Join
            case "bevel":
                join = skia.Paint.kBevel_Join
            case "miter":
                join = skia.Paint.kMiter_Join
            case _:
                join = skia.Paint.kMiter_Join

        paint = skia.Paint(
            Color=self._color_with_global_alpha(self.stroke_style),
            Style=skia.Paint.kStroke_Style,
            AntiAlias=True,
            StrokeWidth=self.line_width,
            StrokeCap=cap,
            StrokeJoin=join,
        )

        if self.line_dash:
            paint.setPathEffect(skia.DashPathEffect.Make(self.line_dash, self.line_dash_offset))

        paint.setBlendMode(_CompositeOpToBlendMode[self.global_composite_operation])
        return paint

    def _create_image_paint(self) -> skia.Paint:
        paint = skia.Paint(
            Color=skia.Color4f(0, 0, 0, self.global_alpha),
        )
        paint.setBlendMode(_CompositeOpToBlendMode[self.global_composite_operation])
        return paint

    # Drawing rectangles

    @override
    def clear_rect(self, x: float, y: float, width: float, height: float):
        paint = skia.Paint(
            Color=skia.Color4f(0, 0, 0, 0),
            Style=skia.Paint.kFill_Style,
            BlendMode=skia.BlendMode.kClear,
        )
        self.skia_canvas.drawRect(skia.Rect.MakeXYWH(x, y, width, height), paint)

    @override
    def fill_rect(self, x: float, y: float, width: float, height: float):
        self.skia_canvas.drawRect(skia.Rect.MakeXYWH(x, y, width, height), self._create_fill_paint())

    @override
    def stroke_rect(self, x: float, y: float, width: float, height: float):
        self.skia_canvas.drawRect(skia.Rect.MakeXYWH(x, y, width, height), self._create_stroke_paint())

    # Drawing text

    def _create_paragraph(
        self, *, text: str, paint: skia.SkPaint, max_width: float | None
    ) -> tuple[float, float, skia.textlayout.Paragraph]:
        return _TEXT_RENDERING.layout_text(
            text=text,
            paint=paint,
            font=self.font,
            width=max_width,
            align=self.text_align,
            baseline=self.text_baseline,
        )

    def _paint_paragraph(
        self,
        *,
        text: str,
        x: float,
        y: float,
        max_width: float | None,
        paint: skia.Paint,
    ):
        dx, dy, paragraph = self._create_paragraph(text=text, paint=paint, max_width=max_width)
        paragraph.paint(self.skia_canvas, x + dx, y + dy)

    @override
    def fill_text(self, text: str, x: float, y: float, max_width: float | None = None):
        self._paint_paragraph(text=text, x=x, y=y, max_width=max_width, paint=self._create_fill_paint())

    @override
    def stroke_text(self, text: str, x: float, y: float, max_width: float | None = None):
        self._paint_paragraph(text=text, x=x, y=y, max_width=max_width, paint=self._create_stroke_paint())

    @override
    def measure_text(self, text: str, max_width: float | None = None):
        _, _, paragraph = self._create_paragraph(text=text, paint=self._create_fill_paint(), max_width=max_width)
        return _TEXT_RENDERING.create_text_metrics(paragraph=paragraph)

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
        self.ellipse(x, y, radius, radius, 0, start, end, counterclockwise=counterclockwise)

    @override
    def arc_to(self, x1: float, y1: float, x2: float, y2: float, radius: float):
        self._ensure_path().arcTo(x1, y1, x2, y2, radius)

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
        path = self._ensure_path()

        # based off of CanonicalizeAngle in Chrome
        new_start_angle = start_angle % math.tau
        if new_start_angle < 0:
            new_start_angle += math.tau
        delta = new_start_angle - start_angle
        start_angle = new_start_angle
        end_angle += delta

        # based off AdjustEndAngle in Chrome
        if not counterclockwise and (end_angle - start_angle) >= math.tau:  # noqa: SIM114
            # draw complete ellipse
            end_angle = start_angle + math.tau
        elif counterclockwise and (start_angle - end_angle) >= math.tau:
            # draw complete ellipse
            end_angle = start_angle + math.tau
        elif not counterclockwise and start_angle > end_angle:
            end_angle = start_angle + (math.tau - (start_angle - end_angle) % math.tau)
        elif counterclockwise and start_angle < end_angle:
            end_angle = start_angle - (math.tau - (end_angle - start_angle) % math.tau)

        if not rotation:
            self._ellipse_helper(path, x, y, radius_x, radius_y, start_angle, end_angle)
            return

        m_r = skia.SkMatrix.rotated(rotation, x, y)
        m_r_i = skia.SkMatrix.rotated(-rotation, x, y)

        path = self._ensure_path()

        path.transform(m_r)
        self._ellipse_helper(path, x, y, radius_x, radius_y, start_angle, end_angle)
        path.transform(m_r_i)

    def _ellipse_helper(
        self,
        path: skia.SkPath,
        x: float,
        y: float,
        radius_x: float,
        radius_y: float,
        start_angle: float,
        end_angle: float,
    ):
        # Mostly based on code in Skia's CanvasKit.
        sweep = math.degrees(end_angle - start_angle)
        start = math.degrees(start_angle)
        oval = skia.Rect.MakeLTRB(x - radius_x, y - radius_y, x + radius_x, y + radius_y)

        # Draw two 180 degree segments as trying to draw 360 degrees at once renders an empty path.
        if math.isclose(abs(sweep), 360):
            half_sweep = sweep / 2
            path.arcTo(oval, start, half_sweep, forceMoveTo=False)
            path.arcTo(oval, start + half_sweep, half_sweep, forceMoveTo=False)
            return

        path.arcTo(oval, start, sweep, forceMoveTo=False)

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

        self.skia_canvas.drawPath(path_, self._create_fill_paint())

    @override
    def stroke(self, path: skia.Path | None = None):
        path_: skia.Path = path or self._ensure_path()
        self.skia_canvas.drawPath(path_, self._create_stroke_paint())

    # Transformations

    @override
    def rotate(self, angle: float):
        self.skia_canvas.rotate(angle * 180.0 / math.pi)

    def rotate_degrees(self, angle: float):
        self.skia_canvas.rotate(angle)

    @override
    def scale(self, x: float, y: float):
        self.skia_canvas.scale(x, y)

    @override
    def translate(self, x: float, y: float):
        self.skia_canvas.translate(x, y)

    @override
    def transform(self, a: float, b: float, c: float, d: float, e: float, f: float):
        # parameters are in column-major order.
        mat = skia.Matrix()
        mat.setAffine([a, b, c, d, e, f])
        self.skia_canvas.concat(mat)

    @override
    def get_transform(self) -> tuple[float, float, float, float, float, float]:
        return tuple(self.skia_canvas.getTotalMatrix().asAffine())

    @override
    def set_transform(self, a: float, b: float, c: float, d: float, e: float, f: float):
        mat = skia.Matrix()
        mat.setAffine([a, b, c, d, e, f])
        self.skia_canvas.setMatrix(mat)

    @override
    def reset_transform(self):
        self.skia_canvas.resetMatrix()

    @override
    def set_camera(self, cx: float, cy: float, width: float, height: float):
        self.skia_canvas.setMatrix(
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
        image: SupportsImageData | ImageData | SkiaImageBitmap | SkiaSVGImage,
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
        if isinstance(image, SkiaSVGImage):
            # SVG images are handled with a bit of nuance.

            # First, try to render at the destination width/height if set, otherwise, render at the intrinsic size.
            r_w = math.ceil(dwidth if dwidth is not None else image.intrinsic_width)
            r_h = math.ceil(dheight if dheight is not None else image.intrinsic_height)

            # If sx, xy, swidth, or sheight aren't specified, then we can use a simple route of having the SVG image
            # render itself at dx, dy, dwidth, dheight. NOTE: This skips any global alpha or composite operation!
            if sx is None and sy is None and swidth is None and sheight is None:
                image.render(self, dx, dy, dwidth, dheight)
                return

            # Otherwise, render it to a bitmap first so the rest of the code can treat it the same.
            image = image.render_to_skia_image(r_w, r_h)

        if not isinstance(image, SkiaImageBitmap):
            image = SkiaImageBitmap(image)

        skia_image = image.skia_image

        w = skia_image.width()
        h = skia_image.height()

        srect = skia.Rect.MakeXYWH(sx or 0, sy or 0, swidth or w, sheight or h)
        drect = skia.Rect.MakeXYWH(dx, dy, dwidth or w, dheight or h)
        paint = self._create_image_paint()

        if self.image_smoothing_enabled:
            options = skia.SamplingOptions(skia.FilterMode(skia.FilterMode.kLinear))
        else:
            options = skia.SamplingOptions(skia.FilterMode(skia.FilterMode.kNearest))

        self.skia_canvas.drawImageRect(
            image=skia_image,
            src=srect,
            dst=drect,
            paint=paint,
            options=options,
            constraint=skia.Canvas.SrcRectConstraint.kFast_SrcRectConstraint,
        )

    # State

    @override
    def save(self):
        self._state_stack.append(Canvas2DState.from_context(self))
        self.skia_canvas.save()

    @override
    def restore(self):
        self._state_stack.pop(0).to_context(self)
        self.skia_canvas.restore()

    @override
    def reset(self):
        raise NotImplementedError()


def measure_text(
    text: str,
    *,
    font: str,
    max_width: float | None = None,
    text_align: TextAlign = "left",
    text_baseline: TextBaseline = "alphabetic",
):
    """Convenience method to measure text without creating a Canvas."""
    paint = skia.Paint(
        Color=skia.Color4f(0, 0, 0, 1),
        Style=skia.Paint.kFill_Style,
    )
    _, _, paragraph = _TEXT_RENDERING.layout_text(
        text=text,
        paint=paint,
        font=font,
        width=max_width,
        align=text_align,
        baseline=text_baseline,
    )
    return _TEXT_RENDERING.create_text_metrics(paragraph=paragraph)


_DEFAULT_FONTS = ["Noto Sans", "Noto Sans Symbols", "Noto Sans Math", "Noto Sans Symbols 2", "Noto Emoji"]


class _TextRendering:
    def __init__(self, default_fonts: Sequence[str] = _DEFAULT_FONTS) -> None:
        super().__init__()
        self.default_fonts = default_fonts
        self.font_manager = self._create_font_manager()
        self.font_collection = self._create_font_collection(
            font_manager=self.font_manager,
            default_fonts=self.default_fonts,
        )
        self.icu = skia.Unicodes.ICU.Make()

    def layout_text(
        self,
        *,
        text: str,
        paint: skia.SkPaint,
        font: str,
        width: float | None,
        align: TextAlign,
        baseline: TextBaseline,
    ) -> tuple[float, float, skia.textlayout.Paragraph]:
        if width is None:
            width = math.inf

        font_info = FontInfo.from_css(font)
        text_style = self.create_text_style(font_info=font_info, paint=paint)
        paragraph_style = self.create_paragraph_style(text_style=text_style, text_align=align)

        builder = self.create_paragraph_builder(paragraph_style=paragraph_style)
        builder.addText(text)

        paragraph = builder.Build()
        paragraph.layout(width)

        # If the width is infinite and align is set to something other that start/left, re-layout the paragraph so
        # that the bounding box strinks to contain the text. This allows fill_text() with text_align to match
        # HTML5 Canvas behavior.
        if width == math.inf and align not in ("left", "start"):
            paragraph.layout(math.ceil(paragraph.MaxIntrinsicWidth))

        x, y = self.create_text_offsets(paragraph=paragraph, align=align, baseline=baseline)

        return x, y, paragraph

    def create_text_metrics(self, *, paragraph: skia.textlayout.Paragraph) -> TextMetrics:
        return TextMetrics(
            width=paragraph.Width,
            height=paragraph.Height,
            actual_bounding_box_left=0,
            actual_bounding_box_right=paragraph.MaxIntrinsicWidth,
            font_bounding_box_ascent=0,
            font_bounding_box_descent=0,
            actual_bounding_box_ascent=0,
            actual_bounding_box_descent=0,
            em_height_ascent=0,
            em_height_descent=0,
            hanging_baseline=0,
            alphabetic_baseline=paragraph.AlphabeticBaseline,
            ideographic_baseline=paragraph.IdeographicBaseline,
        )

    def create_text_offsets(self, *, paragraph, align: TextAlign, baseline: TextBaseline) -> tuple[float, float]:
        match align:
            case "left" | "start":
                x = 0
            case "center":
                x = -paragraph.Width / 2
            case "right" | "end":
                x = -paragraph.Width

        match baseline:
            case "top":
                y = 0
            case "bottom":
                y = -paragraph.Height
            case "middle":
                y = -paragraph.Height / 2
            case "alphabetic":
                y = -paragraph.AlphabeticBaseline
            case "hanging":
                # Not implemented, approximated by using the same as top
                y = 0
            case "ideographic":
                y = -paragraph.IdeographicBaseline

        return x, y

    def _create_font_manager(self):
        with importlib.resources.path(__name__, "resources", "fonts") as fonts:
            return skia.textlayout.TypefaceFontProvider.New_Custom_Directory(os.fspath(fonts))

    def _create_font_collection(self, font_manager: skia.FontMgr, default_fonts: Sequence[str]):
        font_collection = skia.textlayout.FontCollection()
        font_collection.setDefaultFontManager(
            font_manager,
            default_fonts,
        )
        return font_collection

    def create_font_style(self, font_info: FontInfo) -> skia.FontStyle:
        match font_info.weight:
            case "light":
                weight = skia.FontStyle.Weight.kLight_Weight
            case "normal":
                weight = skia.FontStyle.Weight.kNormal_Weight
            case "bold":
                weight = skia.FontStyle.Weight.kBold_Weight
            case _:
                weight = skia.FontStyle.Weight.kNormal_Weight

        match font_info.style:
            case "normal":
                slant = skia.FontStyle.Slant.kUpright_Slant
            case "italic":
                slant = skia.FontStyle.Slant.kItalic_Slant
            case "oblique":
                slant = skia.FontStyle.Slant.kOblique_Slant
            case _:
                slant = skia.FontStyle.Slant.kUpright_Slant

        return skia.FontStyle(weight, skia.FontStyle.Width.kNormal_Width, slant)

    def create_text_style(self, font_info: FontInfo, paint: skia.SkPaint) -> skia.textlayout.TextStyle:
        font_style = self.create_font_style(font_info)
        text_style = skia.textlayout.TextStyle()
        text_style.setFontFamilies([*font_info.families, *self.default_fonts])
        text_style.setForegroundPaint(paint)
        text_style.setFontSize(font_info.size)
        text_style.setFontStyle(font_style)

        return text_style

    def create_paragraph_style(
        self, text_style: skia.TextStyle, text_align: TextAlign
    ) -> skia.textlayout.ParagraphStyle:
        match text_align:
            case "left":
                align = skia.textlayout.TextAlign.kLeft
            case "right":
                align = skia.textlayout.TextAlign.kRight
            case "center":
                align = skia.textlayout.TextAlign.kCenter
            case "start":
                align = skia.textlayout.TextAlign.kStart
            case "end":
                align = skia.textlayout.TextAlign.kEnd
            case _:
                align = skia.textlayout.TextAlign.kLeft

        paragraph_style = skia.textlayout.ParagraphStyle()
        paragraph_style.setTextStyle(text_style)
        paragraph_style.setTextAlign(align)

        return paragraph_style

    def create_paragraph_builder(
        self, paragraph_style: skia.textlayout.ParagraphStyle
    ) -> skia.textlayout.ParagraphBuilder:
        return skia.textlayout.ParagraphBuilder.make(
            paragraph_style,
            self.font_collection,
            self.icu,
        )


_TEXT_RENDERING = _TextRendering()

_CompositeOpToBlendMode: dict[GlobalCompositeOperation, skia.BlendMode] = {
    "source-over": skia.BlendMode.kSrcOver,
    "source-in": skia.BlendMode.kSrcIn,
    "source-out": skia.BlendMode.kSrcOut,
    "source-atop": skia.BlendMode.kSrcATop,
    "destination-over": skia.BlendMode.kDstOver,
    "destination-in": skia.BlendMode.kDstIn,
    "destination-out": skia.BlendMode.kDstOut,
    "destination-atop": skia.BlendMode.kDstATop,
    "lighter": skia.BlendMode.kPlus,
    "copy": skia.BlendMode.kSrc,
    "xor": skia.BlendMode.kXor,
    "multiply": skia.BlendMode.kMultiply,
    "screen": skia.BlendMode.kScreen,
    "overlay": skia.BlendMode.kOverlay,
    "darken": skia.BlendMode.kDarken,
    "lighten": skia.BlendMode.kLighten,
    "color-dodge": skia.BlendMode.kColorDodge,
    "color-burn": skia.BlendMode.kColorBurn,
    "hard-light": skia.BlendMode.kHardLight,
    "soft-light": skia.BlendMode.kSoftLight,
    "difference": skia.BlendMode.kDifference,
    "exclusion": skia.BlendMode.kExclusion,
    "hue": skia.BlendMode.kHue,
    "saturation": skia.BlendMode.kSaturation,
    "color": skia.BlendMode.kColor,
    "luminosity": skia.BlendMode.kLuminosity,
}
