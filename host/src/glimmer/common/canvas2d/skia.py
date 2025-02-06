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

import importlib.resources
import os
from pathlib import Path
from typing import Self, override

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
                alphaType=skia.AlphaType.kOpaque_AlphaType,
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


def _force_rgba(src: skia.Image) -> skia.Image:
    # Force RGBA colortype since by default, skia-python will load images using N32 which can be BGRA on some platforms.
    #
    # See:
    # - https://github.com/kyamagu/skia-python/issues/191
    # - https://github.com/google/skia/blob/main/include/core/SkColorType.h#L58-L62
    if src.colorType() == skia.kRGBA_8888_ColorType:
        return src
    img_info = skia.ImageInfo.Make(
        width=src.width(),
        height=src.height(),
        ct=skia.ColorType.kRGBA_8888_ColorType,
        at=src.alphaType(),
        cs=src.colorSpace(),
    )
    dst = bytearray(img_info.computeMinByteSize())
    src.readPixels(img_info, dst, img_info.minRowBytes(), 0, 0)
    return skia.Image.frombytes(
        dst,
        (img_info.width(), img_info.height()),
        img_info.colorType(),
        img_info.alphaType(),
        img_info.colorSpace(),
    )


class SkiaCanvas(ImageEncodingWithToImageMixin, ICanvas):
    def __init__(
        self,
        width: int,
        height: int,
    ):
        super().__init__()
        # Force RGBA colortype since by default, skia-python will use N32 which can be BGRA on some platforms.
        # See:
        # - https://github.com/kyamagu/skia-python/issues/191
        # - https://github.com/google/skia/blob/main/include/core/SkColorType.h#L58-L62
        img_info = skia.ImageInfo.Make(
            width=width,
            height=height,
            ct=skia.ColorType.kRGBA_8888_ColorType,
            at=skia.AlphaType.kPremul_AlphaType,
        )
        self.skia_surface = skia.Surfaces.MakeRaster(img_info)
        self.width = width
        self.height = height

    @classmethod
    def from_image(cls, src: SupportsImageData):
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
    def to_image(self) -> SkiaImageBitmap:
        return SkiaImageBitmap(self.skia_surface.makeImageSnapshot())


class SkiaCanvasRenderingContext2D(ICanvasRenderingContext2D):
    def __init__(self, canvas: SkiaCanvas):
        super().__init__()
        self.canvas = canvas
        self._skcanvas = canvas.skia_surface.getCanvas()
        self._state_stack: list[Canvas2DState] = []
        self._path: skia.Path | None = None

        self._font_mgr = _create_fontmgr()
        self._font_collection = skia.textlayout.FontCollection()
        self._font_collection.setDefaultFontManager(self._font_mgr, "Noto Sans")
        self._icu = skia.Unicodes.ICU.Make()

    # Internals

    def _color_with_global_alpha(self, value: Color) -> skia.Color4f:
        color4f = ensure_color4f(value)
        skia_color = skia.Color4f(color4f)
        skia_color.fA = skia_color.fA * self.global_alpha
        return skia_color

    def _make_fill_paint(
        self,
    ) -> skia.Paint:
        paint = skia.Paint(
            Color=self._color_with_global_alpha(self.fill_style),
            Style=skia.Paint.kFill_Style,
            AntiAlias=True,
        )
        paint.setBlendMode(_CompositeOpToBlendMode[self.global_composite_operation])
        return paint

    def _make_stroke_paint(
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

    def _make_image_paint(self) -> skia.Paint:
        paint = skia.Paint(
            Color=skia.Color4f(0, 0, 0, self.global_alpha),
        )
        paint.setBlendMode(_CompositeOpToBlendMode[self.global_composite_operation])
        return paint

    # Text drawing internals

    def _make_text_style(self, paint: skia.SkPaint) -> skia.textlayout.TextStyle:
        font_info = FontInfo.from_css(self.font)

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

        font_style = skia.FontStyle(weight, skia.FontStyle.Width.kNormal_Width, slant)

        text_style = skia.textlayout.TextStyle()
        text_style.setFontFamilies([*font_info.families, "Noto Sans"])
        text_style.setForegroundPaint(paint)
        text_style.setFontSize(font_info.size)
        text_style.setFontStyle(font_style)

        return text_style

    def _make_paragraph(self, text: str, paint: skia.SkPaint) -> skia.textlayout.Paragraph:
        text_style = self._make_text_style(paint)

        match self.text_align:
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

        paragraph_builder = skia.textlayout.ParagraphBuilder.make(
            paragraph_style,
            self._font_collection,
            self._icu,
        )
        paragraph_builder.addText(text)
        paragraph = paragraph_builder.Build()

        paragraph.layout(self.canvas.width)

        return paragraph

    # Drawing rectangles

    @override
    def clear_rect(self, x: float, y: float, width: float, height: float):
        paint = skia.Paint(
            Color=skia.Color4f(0, 0, 0, 0),
            Style=skia.Paint.kFill_Style,
            BlendMode=skia.BlendMode.kClear,
        )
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
        paragraph = self._make_paragraph(text, self._make_fill_paint())
        paragraph.paint(self._skcanvas, x, y)

    @override
    def stroke_text(self, text: str, x: float, y: float):
        paragraph = self._make_paragraph(text, self._make_stroke_paint())
        paragraph.paint(self._skcanvas, x, y)

    @override
    def measure_text(self, text: str):
        paragraph = self._make_paragraph(text, self._make_fill_paint())
        return TextMetrics(
            width=paragraph.MaxIntrinsicWidth,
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
    def get_transform(self) -> tuple[float, float, float, float, float, float]:
        return tuple(self._skcanvas.getTotalMatrix().asAffine())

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
        image: SupportsImageData | ImageData,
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
        skia_image = SkiaImageBitmap(image).skia_image
        w = skia_image.width()
        h = skia_image.height()

        srect = skia.Rect.MakeXYWH(sx or 0, sy or 0, swidth or w, sheight or h)
        drect = skia.Rect.MakeXYWH(dx, dy, dwidth or w, dheight or h)
        paint = self._make_image_paint()

        self._skcanvas.drawImageRect(
            image=skia_image,
            src=srect,
            dst=drect,
            paint=paint,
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


def _create_fontmgr():
    # TODO: For the time being, we only support a single font - Noto Sans with Noto's math symbols added. Once
    # skia-python is able to support SkFontMgr_New_Custom_Directory() we can use that instead.
    # https://github.com/kyamagu/skia-python/issues/291
    with importlib.resources.path(__name__, "resources", "notosans-notosansmath-regular.ttf") as notosans:
        return skia.FontMgr.OneFontMgr(os.fspath(notosans))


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
