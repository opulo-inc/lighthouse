# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Common implementation details that can be used for any Canvas2D implementation."""

import dataclasses
from pathlib import Path
from typing import Literal, Self

import numpy as np

from .types import (
    Color,
    EncodedImageFormat,
    GlobalCompositeOperation,
    ICanvasRenderingContext2D,
    ImageData,
    LineDash,
    TextAlign,
    TextBaseline,
)


@dataclasses.dataclass
class Canvas2DState:
    """
    Helper class to contain the state saved/restored by save()/restore().

    See:
    - https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/save
    """

    global_alpha: float = 1
    global_composite_operation: GlobalCompositeOperation = "source-over"
    line_width: int | float = 1.0
    line_cap = "butt"
    line_join = "miter"
    miter_limit = 10
    line_dash: LineDash = None
    line_dash_offset: int | float = 0
    font = "10px sans-serif"
    fill_style: Color = (0, 0, 0, 1)
    shadow_offset: tuple[float, float] = (0, 0)
    shadow_blur = 0
    shadow_color: Color = (0, 0, 0, 0)
    stroke_style: Color = (0, 0, 0, 1)
    text_align: TextAlign = "left"
    text_baseline: TextBaseline = "alphabetic"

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


def encoded_image_format_from_path(path: Path | str) -> EncodedImageFormat:
    """Returns the expected encoded image format given a path, for example, "image.jpeg" would return "jpg"."""
    ext = Path(path).suffix.lower()
    match ext:
        case ".png":
            return "png"
        case ".jpg" | ".jpeg":
            return "jpg"
        case ".webp":
            return "webp"
        case _:
            msg = f"Unsupported format {ext}"
            raise ValueError(msg)


def default_encoded_image_quality(format: EncodedImageFormat) -> float:
    """Returns the default encoding quality for the given image format."""
    match format:
        case "png" | "webp":
            return 1.0
        case "jpg":
            return 0.95


def create_blank_image_data(width: int, height: int, fill: Color = (0, 0, 0, 1)) -> ImageData:
    """Creates an raw image data with the given width and height and fill."""
    fill_uint8 = (np.array(fill) * 255).astype(dtype=np.uint8)
    return np.full((height, width, 4), fill_value=fill_uint8, dtype=np.uint8)
