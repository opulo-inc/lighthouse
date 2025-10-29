# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Common implementation details that can be used for any Canvas2D implementation."""

import dataclasses
from binascii import b2a_base64
from pathlib import Path
from typing import Literal, Protocol, Self, override

import numpy as np

from .color import ensure_color4f
from .types import (
    Color,
    FSPathLike,
    GlobalCompositeOperation,
    ICanvasRenderingContext2D,
    IImageBitmap,
    ImageData,
    ImageMIMETypeOrAlias,
    ImageMIMETypes,
    LineCap,
    LineDash,
    LineJoin,
    SupportsImageEncoding,
    SupportsToImage,
    TextAlign,
    TextBaseline,
)


@dataclasses.dataclass(slots=True)
class Canvas2DState:
    """
    Helper class to contain the state saved/restored by save()/restore().

    See:
    - https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/save
    """

    global_alpha: float = 1
    global_composite_operation: GlobalCompositeOperation = "source-over"
    line_width: int | float = 1.0
    line_cap: LineCap = "butt"
    line_join: LineJoin = "miter"
    miter_limit: float = 10
    line_dash: LineDash = None
    line_dash_offset: int | float = 0
    font: str = "10px sans-serif"
    fill_style: Color = (0, 0, 0, 1)
    shadow_offset: tuple[float, float] = (0, 0)
    shadow_blur: float = 0
    shadow_color: Color = (0, 0, 0, 0)
    stroke_style: Color = (0, 0, 0, 1)
    text_align: TextAlign = "left"
    text_baseline: TextBaseline = "alphabetic"
    image_smoothing_enabled: bool = True

    @classmethod
    def from_context(cls, context: ICanvasRenderingContext2D):
        keys = [field.name for field in dataclasses.fields(cls)]
        data = {key: getattr(context, key) for key in keys if hasattr(context, key)}
        return cls(**data)

    def to_context(self, context: ICanvasRenderingContext2D):
        keys = [field.name for field in dataclasses.fields(self)]
        for key in keys:
            if not hasattr(context, key):
                continue
            setattr(context, key, getattr(self, key))


@dataclasses.dataclass(slots=True, frozen=True)
class FontInfo:
    style: Literal["italic", "oblique", "normal"] = "normal"
    weight: Literal["light", "normal", "bold"] = "normal"
    families: list[str] = dataclasses.field(default_factory=list)
    size: float = 16

    @classmethod
    def from_css(cls, value: str) -> Self:
        """Extremely limited implementation of parsing css font style rules.
        Supported formats:
        - `10px Arial`                         font-size font-family
        - `10px Times New Roman`               font-size font-family
        - `10px "Times New Roman"`             font-size font-family
        - `bold 10px Arial`                    font-weight font-size font-family
        - `italic 10px Arial`                  font-style font-size font-family
        - `italic bold 10px Arial`             font-style font-weight font-size font-family
        - `italic bold 10px Arial, Roboto`     font-style font-weight font-size font-family

        See:
        - https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/font
        - https://developer.mozilla.org/en-US/docs/Web/CSS/font
        """
        parts = value.split(" ")

        font_style = "normal"
        font_weight = "normal"
        font_family = "Arial"
        font_size = None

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

        font_families = [f.strip().strip('"') for f in font_family.split(",")]

        if font_size:
            try:
                font_size = float(font_size[:-2])
            except ValueError:
                font_size = 16

        if not font_size:
            font_size = 16

        return cls(style=font_style, weight=font_weight, families=font_families, size=font_size)


class ImageEncodingMixin(SupportsImageEncoding, Protocol):
    """Helper mixin for SupportsImageEncoding allowing subclasses to just implement `encode()` to get all of the
    functionality needed."""

    @override
    def save(self, filename: FSPathLike, quality: float | None = None):
        filename = Path(filename)
        mime_type = image_mime_type_from_path(filename)
        encoded = self.encode(mime_type=mime_type, quality=quality)
        filename.write_bytes(encoded)

    @override
    def to_data_url(self, mime_type: ImageMIMETypeOrAlias = "image/png", quality: float | None = None) -> str:
        mime_type = ensure_image_mime_type(mime_type)
        return create_data_url(mime_type=mime_type, data=self.encode(mime_type=mime_type, quality=quality))

    @override
    def _repr_png_(self) -> bytes | None:
        return self.encode("png")

    @override
    def _repr_jpeg_(self) -> bytes | None:
        return self.encode("jpg")


class ImageEncodingWithToImageMixin(SupportsToImage, SupportsImageEncoding, Protocol):
    """Helper mixin for SupportsImageEncoding allowing subclasses to just implement `to_image()` to get all of the
    functionality needed."""

    def __image_data__(self):
        return self.to_image().__image_data__()

    @override
    def encode(self, mime_type: ImageMIMETypeOrAlias = "image/png", quality: float | None = None) -> bytes:
        return self.to_image().encode(mime_type=mime_type, quality=quality)

    @override
    def save(self, filename: FSPathLike, quality: float | None = None):
        self.to_image().save(filename=filename, quality=quality)

    @override
    def to_data_url(self, mime_type: ImageMIMETypeOrAlias = "image/png", quality: float | None = None) -> str:
        return self.to_image().to_data_url(mime_type=mime_type, quality=quality)

    @override
    def _repr_png_(self) -> bytes | None:
        return self.to_image().encode("png")

    @override
    def _repr_jpeg_(self) -> bytes | None:
        return self.to_image().encode("jpg")


class BaseImageBitmap(ImageEncodingMixin, IImageBitmap, Protocol):
    """Helper base class for IImageBitmap implementations that provides sensible default implementations for
    a few methods."""

    width: int
    height: int

    def __init__(self, *, width: int, height: int):
        super().__init__()
        self.width = width
        self.height = height

    @override
    def data(self) -> ImageData:
        return self.__image_data__()

    @override
    def copy(self) -> Self:
        return self.__copy__()


def ensure_image_mime_type(value: ImageMIMETypeOrAlias) -> ImageMIMETypes:
    match value:
        case "png" | "image/png":
            return "image/png"
        case "jpeg" | "jpg" | "image/jpeg":
            return "image/jpeg"
        case "webp" | "image/webp":
            return "image/webp"


def image_mime_type_from_path(path: FSPathLike) -> ImageMIMETypes:
    """Returns the expected encoded image MIME type given a path, for example, "image.jpg" would return "image/jpeg"."""
    ext = Path(path).suffix.lower()
    match ext:
        case ".png":
            return "image/png"
        case ".jpg" | ".jpeg":
            return "image/jpeg"
        case ".webp":
            return "image/webp"
        case _:
            msg = f"Unsupported format {ext} for path {path}, expected png, jpeg, or webp"
            raise ValueError(msg)


def default_image_quality_for_mime_type(mime_type: ImageMIMETypeOrAlias) -> float:
    """Returns the default encoding quality for the given image format."""
    match ensure_image_mime_type(mime_type):
        case "image/png" | "image/webp":
            return 1.0
        case "image/jpeg":
            return 0.95


def create_data_url(*, mime_type: str, data: bytes):
    encoded = b2a_base64(data, newline=False).decode("ascii")
    url = f"data:{mime_type};base64,{encoded}"
    return url


def create_blank_image_data(width: int, height: int, fill: Color = (0, 0, 0, 1)) -> ImageData:
    """Creates an raw image data with the given width and height and fill."""
    fill = ensure_color4f(fill)
    fill_uint8 = (np.array(fill) * 255).astype(dtype=np.uint8)
    return np.full((height, width, 4), fill_value=fill_uint8, dtype=np.uint8)
