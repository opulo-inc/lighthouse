# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Aliases for the default Canvas2D implementation.

Currently Skia is our only implementation, but if we ever need to switch this is were we could swap it out.
"""

from .skia import SkiaCanvas, SkiaCanvasRenderingContext2D, SkiaImageBitmap

Canvas = SkiaCanvas
CanvasRenderingContext2D = SkiaCanvasRenderingContext2D
ImageBitmap = SkiaImageBitmap
