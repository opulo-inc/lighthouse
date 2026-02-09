# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Type definitions for Canvas2D.

While this mostly sticks to the Web API specs, there's a few changes that make this all easier to use in
Python.

See:
- https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D
"""

from __future__ import annotations

import os
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal, Protocol, Self, runtime_checkable

import numpy as np

type FSPathLike = os.PathLike[str] | str
type Color4f = tuple[float, float, float, float]
"""An RGBA color represented as four values between 0 and 1."""
type ColorValue = str
"""A CSS color value"""
type Color = ColorValue | Color4f
type LineDash = None | Sequence[float | int]
type FillRule = Literal["nonzero", "evenodd"]
type Matrix3x2 = tuple[float, float, float, float, float, float]
type TextAlign = Literal["left", "right", "center", "start", "end"]
type TextBaseline = Literal["top", "hanging", "middle", "alphabetic", "ideographic", "bottom"]
type LineCap = Literal["butt", "round", "square"]
type LineJoin = Literal["round", "bevel", "miter"]
type GlobalCompositeOperation = Literal[
    "source-over",
    "source-in",
    "source-out",
    "source-atop",
    "destination-over",
    "destination-in",
    "destination-out",
    "destination-atop",
    "lighter",
    "copy",
    "xor",
    "multiply",
    "screen",
    "overlay",
    "darken",
    "lighten",
    "color-dodge",
    "color-burn",
    "hard-light",
    "soft-light",
    "difference",
    "exclusion",
    "hue",
    "saturation",
    "color",
    "luminosity",
]
type ImageMIMETypes = Literal["image/png", "image/jpeg", "image/webp"]
type ImageMIMEAliases = Literal["png", "jpg", "jpeg", "webp"]
type ImageMIMETypeOrAlias = ImageMIMETypes | ImageMIMEAliases


class IPath2D(Protocol):
    """Abstract Path2D

    See: https://developer.mozilla.org/en-US/docs/Web/API/Path2D
    """

    # TODO: at some point we might want to actually put together an interface for this.


type ImageData = np.ndarray[Any, np.dtype[np.uint8]]


@runtime_checkable
class SupportsImageData(Protocol):
    def __image_data__(self) -> ImageData:
        """Returns image data as a numpy array. The array should be in RGBA8 format, in the shape of [height, width, 4]."""
        ...


@runtime_checkable
class SupportsImageEncoding(Protocol):
    def save(self, filename: FSPathLike, quality: float | None = None):
        """Encodes and saves the image to the given filename."""
        ...

    def encode(self, mime_type: ImageMIMETypeOrAlias = "image/png", quality: float | None = None) -> bytes:
        """Encodes the image to the specified format.

        Roughly the same as HTMLCanvasElement.toBlob()

        Ref: https://developer.mozilla.org/en-US/docs/Web/API/HTMLCanvasElement/toBlob
        """
        ...

    def to_data_url(self, mime_type: ImageMIMETypeOrAlias = "image/png", quality: float | None = None) -> str:
        """Encodes the image to the specified format.

        Roughly the same as HTMLCanvasElement.toDataURL()

        Ref: https://developer.mozilla.org/en-US/docs/Web/API/HTMLCanvasElement/toDataURL
        """
        ...

    def _repr_png_(self) -> bytes | None:
        """Rich repr for IPython"""
        return self.encode("image/png")

    def _repr_jpeg_(self) -> bytes | None:
        """Rich repr for IPython"""
        return self.encode("image/jpeg")


@runtime_checkable
class IImageBitmap(SupportsImageData, SupportsImageEncoding, Protocol):
    """Abstract class for image bitmaps.

    See:
    - https://developer.mozilla.org/en-US/docs/Web/API/ImageBitmap
    """

    width: int
    height: int

    def data(self) -> ImageData:
        """Returns a view or copy of the underlying RGBA data, should be equivalent to `__image_data__()`"""
        ...

    def copy(self) -> Self:
        """Returns a copy of this image, should be equivalent to `__copy__()`"""
        ...

    def __copy__(self) -> Self: ...


class IImageBitmapCreator(Protocol):
    @classmethod
    def load(cls, filename_or_bytes: FSPathLike | bytes) -> IImageBitmap:
        """Loads the image from a given filename or encoded bytes."""
        ...

    @classmethod
    def create(cls, width: int, height: int, fill: Color = (0, 0, 0, 1)) -> IImageBitmap:
        """Creates a blank image with the given dimensions"""
        ...


@runtime_checkable
class SupportsToImage(Protocol):
    def to_image(self) -> IImageBitmap:
        """Returns an ImageBitmap representation of an object's state."""
        ...


type ImageLike = IImageBitmap | SupportsToImage | SupportsImageData | ImageData


class ICanvas(SupportsImageData, SupportsToImage, SupportsImageEncoding, Protocol):
    """Abstract class for Canvas.

    See: https://developer.mozilla.org/en-US/docs/Web/API/HTMLCanvasElement
    """

    width: int
    height: int

    def get_context(self) -> ICanvasRenderingContext2D: ...


class ICanvasRenderingContext2D(Protocol):
    """Abstract class for the rendering context for Canvas.

    See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D
    """

    canvas: ICanvas

    # Drawing rectangles

    def clear_rect(self, x: float, y: float, width: float, height: float):
        """Sets all pixels in the rectangle defined by starting point (x, y) and size (width, height) to transparent
        black, erasing any previously drawn content.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/clearRect
        """
        ...

    def fill_rect(self, x: float, y: float, width: float, height: float):
        """Draws a filled rectangle at (x, y) position whose size is determined by width and height, using the current
        fill style.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/fillRect
        """
        ...

    def stroke_rect(self, x: float, y: float, width: float, height: float):
        """Paints a rectangle at (x, y) position whose size is determined by width and height, using the current
        stroke style.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/strokeRect
        """
        ...

    # Drawing text

    def fill_text(self, text: str, x: float, y: float) -> None:
        """Draws (fills) a given text at the given (x, y) position.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/fillText
        """
        ...

    def stroke_text(self, text: str, x: float, y: float) -> None:
        """Draws (strokes) a given text at the given (x, y) position.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/strokeText
        """
        ...

    def measure_text(self, text: str) -> TextMetrics:
        """Measures the given text's size.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/measureText
        """
        ...

    # Line styles
    line_width: float = 1
    """Width of lines. Default 1.0.

    See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/lineWidth
    """

    line_cap: LineCap = "butt"
    """Determines the shape used to draw the end points of lines.

    See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/lineCap
    """

    line_join: LineJoin = "miter"
    """Determines the shape used to join two line segments where they meet.

    See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/lineJoin
    """

    line_dash: LineDash = None
    """The current line dash pattern array containing an even number of non-negative numbers.

    See:
    - https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/getLineDash
    - https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/setLineDash
    """

    line_dash_offset: float = 0
    """
    A float specifying the amount of the line dash offset. The default value is 0.0.

    See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/lineDashOffset
    """

    # Text styles

    font: str = ""
    """Specifies the current font used when drawing text. This string uses the same syntax as the CSS `font`
    property.

    See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/font
    """

    text_align: TextAlign = "left"
    """Specifies the current text alignment used when drawing text.

    See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/textAlign
    """

    text_baseline: TextBaseline = "alphabetic"
    """Specifies the current text baseline used when drawing text.

    See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/textBaseline
    """

    # Fill and stroke styles

    fill_style: Color = (0, 0, 0, 1)
    """Color or style to use inside shapes. Default (0, 0, 0, 1) (black).

    See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/fillStyle
    """

    stroke_style: Color = (0, 0, 0, 1)
    """Color or style to use for the lines around shapes. Default (0, 0, 0, 1) (black).

    See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/fillStyle
    """

    # Gradients and patterns

    # Shadows

    # Paths

    def begin_path(self):
        """Starts a new path by emptying the list of sub-paths. Call this method when you want to create a new path.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/beginPath
        """
        ...

    def close_path(self):
        """Causes the point of the pen to move back to the start of the current sub-path. It tries to draw a straight
        line from the current point to the start. If the shape has already been closed or has only one point, this
        function does nothing.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/closePath
        """
        ...

    def move_to(self, x: float, y: float):
        """Moves the starting point of a new sub-path to the (x, y) coordinates.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/moveTo"""
        ...

    def line_to(self, x: float, y: float):
        """Connects the last point in the current sub-path to the specified (x, y) coordinates with a straight line.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/moveTo"""
        ...

    def line_segment(self, x1: float, y1: float, x2: float, y2: float):
        """Shortcut for `moveTo(x1, y1), lineTo(x2, y2)`. (non-standard)"""
        ...

    def bezier_curve_to(self, cp1x: float, cp1y: float, cp2x: float, cp2y: float, x: float, y: float):
        """Adds a cubic Bézier curve to the current path.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/bezierCurveTo"""
        ...

    def quadratic_curve_to(self, cpx: float, cpy: float, x: float, y: float):
        """Adds a quadratic Bézier curve to the current path

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/quadradicCurveTo"""
        ...

    def arc(self, x: float, y: float, radius: float, start: float, end: float, *, counterclockwise: bool = False):
        """Adds a circular arc to the current path.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/arc"""
        ...

    def arc_to(self, x1: float, y1: float, x2: float, y2: float, radius: float):
        """Adds an arc to the current path with the given control points and radius, connected to the previous point
        by a straight line.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/arcTo"""
        ...

    def polygon(self, *points: tuple[float, float]):
        """Adds a polygon defined by a sequence of points to the current path. (non-standard)"""
        ...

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
        ...

    def circle(self, x: float, y: float, radius: float, *, counterclockwise: bool = False):
        """Adds a circle to the current path. (non-standard)"""
        ...

    def rect(self, x: float, y: float, width: float, height: float):
        """Creates a path for a rectangle at position (x, y) with a size that is determined by width and height.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/rect
        """
        ...

    def round_rect(self, x: float, y: float, width: float, height: float, radii: float | tuple[float, float]):
        """Creates a path for a rounded rectangle with a specified position, width, height, and corner radii.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/roundRect
        """
        ...

    # Drawing paths

    def fill(self, *, fill_rule: FillRule = "nonzero", path: IPath2D | None = None):
        """Fills the current sub-paths with the current fill style.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/fill
        """
        ...

    def stroke(self, path: IPath2D | None = None):
        """Strokes the current sub-paths with the current stroke style..

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/stroke
        """
        ...

    # Transformations

    def get_transform(self) -> Matrix3x2:
        """Retrieves the current transformation matrix being applied to the context.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/getTransform
        """
        ...

    def set_transform(self, a: float, b: float, c: float, d: float, e: float, f: float):
        """Replaces the current transformation matrix.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/setTransform
        """
        ...

    def rotate(self, angle: float):
        """Adds a rotation to the transformation matrix. The angle argument represents a clockwise rotation angle and
        is expressed in radians.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/rotate
        """
        ...

    def scale(self, x: float, y: float):
        """Adds a scaling transformation to the canvas units by x horizontally and by y vertically.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/scale
        """
        ...

    def translate(self, x: float, y: float):
        """Adds a translation transformation by moving the canvas and its origin x horizontally and y vertically on
        the grid.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/translate
        """
        ...

    def transform(self, a: float, b: float, c: float, d: float, e: float, f: float): ...

    def reset_transform(self):
        """Resets the current transform by the identity matrix.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/resetTransform
        """
        ...

    def set_camera(self, cx: float, cy: float, width: float, height: float):
        """Sets the transform based on a virtual camera, so that the viewport into the scene contains the given
        rectangle described by the center (x, y) and the given width and height. (non-standard)
        """
        ...

    # Compositing

    global_alpha: float = 1.0
    """
    Specifies the alpha (transparency) value that is applied to shapes and images before they are drawn onto the canvas.

    See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/globalAlpha
    """

    global_composite_operation: GlobalCompositeOperation = "source-over"
    """
    Sets the type of compositing operation to apply when drawing new shapes.

    See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/globalCompositeOperation
    """

    # Drawing images

    image_smoothing_enabled: bool = True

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
        """Draws the specified image.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/drawImage
        """
        ...

    # State

    def save(self):
        """Saves the current drawing style state using a stack so you can revert any change you make to it using
        `restore()`.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/save
        """
        ...

    def restore(self):
        """Restores the drawing style state to the last element on the 'state stack' saved by `save()`.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/restore
        """
        ...

    def reset(self):
        """Resets the rendering context, including the backing buffer, the drawing state stack, path, and styles.

        See: https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/reset
        """
        ...


@dataclass(slots=True, frozen=True, kw_only=True)
class TextMetrics:
    """Dimensions of a piece of text.

    See: https://developer.mozilla.org/en-US/docs/Web/API/TextMetrics
    """

    width: float
    height: float
    actual_bounding_box_left: float
    actual_bounding_box_right: float
    font_bounding_box_ascent: float
    font_bounding_box_descent: float
    actual_bounding_box_ascent: float
    actual_bounding_box_descent: float
    em_height_ascent: float
    em_height_descent: float
    hanging_baseline: float
    alphabetic_baseline: float
    ideographic_baseline: float
