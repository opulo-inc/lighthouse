# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common.canvas2d import CanvasRenderingContext2D, IImageBitmap
from glimmer.common.canvas2d.skia import SkiaSVGImage
from glimmer.common.geometry import Matrix3, OBBox2


def draw_image_upright(img: IImageBitmap | SkiaSVGImage, ctx: CanvasRenderingContext2D, dst: OBBox2):
    """A helper for drawing images the right-way up even when the Y-axis is inverted."""
    m3 = Matrix3.create_from_affine(*ctx.get_transform())

    dst_ = dst.transform(m3)
    w, h = dst_.size
    w2, h2 = w / 2, h / 2

    ctx.save()
    ctx.reset_transform()
    ctx.translate(*dst_.center)
    ctx.rotate(dst_.rotation.radians)
    ctx.draw_image(img, dx=-w2, dy=-h2, dwidth=w, dheight=h)
    ctx.restore()
