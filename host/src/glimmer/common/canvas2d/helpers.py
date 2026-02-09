# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal

import numpy as np

from glimmer.common.geometry import Angle, Matrix3, Vec2

from .default import Canvas, ImageBitmap
from .types import IImageBitmap, ImageLike, SupportsImageData, SupportsToImage


def to_image(value: ImageLike) -> IImageBitmap:
    """Helper to convert any image-like type to an `IImageBitmap`."""
    if isinstance(value, IImageBitmap):
        return value

    if isinstance(value, SupportsImageData):
        return ImageBitmap(value)

    if isinstance(value, SupportsToImage):
        return value.to_image()

    if isinstance(value, np.ndarray):  # pyright: ignore[reportUnnecessaryIsInstance]
        return ImageBitmap(value)

    msg = f"value is not an image-like: {type(value)!r}"
    raise TypeError(msg)


@dataclass(slots=True)
class ImageTransforms:
    """Helper for creating a matrix used to perform common image transformations.

    Transformations are applied in the order flip, scale, rotate, then translate. Rotation is done counterclockwise,
    matching typical operations in photo editors.
    """

    flip_vertical: bool = False
    flip_horizontal: bool = False
    scale_x: float = 1
    scale_y: float = 1
    rotate: float = 0  # degrees
    translate_x: float = 0
    translate_y: float = 0

    def matrix3(self) -> Matrix3:
        m_flip = Matrix3.create_scale(-1 if self.flip_horizontal else 1, -1 if self.flip_vertical else 1)
        m_scale = Matrix3.create_scale(self.scale_x, self.scale_y)
        m_rotate = Matrix3.create_rotation(Angle(degrees=-self.rotate))
        m_translate = Matrix3.create_translation(self.translate_x, self.translate_y)

        return m_translate @ m_rotate @ m_scale @ m_flip


def transform_image(
    src: ImageLike,
    matrix_or_transforms: Matrix3 | ImageTransforms,
    origin: Vec2 | Literal["center"] = "center",
) -> IImageBitmap:
    """Given an image, apply the given image transforms or transformation matrix.

    The `origin` essentially wraps the transform in a translation, exactly how CSS `transform` and `transform_origin`
    work.
    """
    src = to_image(src)

    if origin == "center":
        origin = Vec2(src.width / 2, src.height / 2)

    if isinstance(matrix_or_transforms, ImageTransforms):
        matrix = matrix_or_transforms.matrix3()
    else:
        matrix = matrix_or_transforms

    mt = Matrix3.create_translation(*(-origin))
    mti = mt.inverse()
    m = mti @ matrix @ mt

    # Note: not using .from_image() to avoid drawing the image twice.
    canvas = Canvas(src.width, src.height)
    ctx = canvas.get_context()

    ctx.set_transform(*m.to_affine())

    ctx.draw_image(src)

    return canvas.to_image()


def stack_images(
    imgs: Iterable[ImageLike],
    direction: Literal["horizontal", "vertical"] = "horizontal",
) -> IImageBitmap:
    imgs = [to_image(img) for img in imgs]

    widths = [img.width for img in imgs]
    heights = [img.height for img in imgs]

    frame_width = max(widths)
    frame_height = max(heights)
    total_width = sum(widths)
    total_height = sum(heights)

    if direction == "horizontal":
        cvs = Canvas(total_width, frame_height)
        ctx = cvs.get_context()
        dx = 0
        for img in imgs:
            dy = (frame_height - img.height) / 2
            ctx.draw_image(img, dx=dx, dy=dy)
            dx += img.width
    else:
        cvs = Canvas(frame_width, total_height)
        ctx = cvs.get_context()
        dy = 0
        for img in imgs:
            dx = (frame_width - img.width) / 2
            ctx.draw_image(img, dx=dx, dy=dy)
            dy += img.height

    return cvs.to_image()
