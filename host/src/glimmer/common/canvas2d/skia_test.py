# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import override

import numpy as np
import pytest
import skia

from glimmer.common.testing import resources

from .skia import SkiaCanvas, SkiaImageBitmap
from .types import ImageMIMETypeOrAlias, SupportsImageData


def make_skia_image():
    img = skia.Image.open(str(resources.path("resources/red-4x4.png")))
    if img.colorType() == skia.ColorType.kBGRA_8888_ColorType:
        img.convert(colorType=skia.kRGBA_8888_ColorType, alphaType=img.alphaType())
    return img


trans_black_4x4_pixels = np.array([[0, 0, 0, 0] * 16], dtype=np.uint8).reshape((4, 4, 4))
red_4x4_pixels = np.array([[255, 0, 0, 255] * 16], dtype=np.uint8).reshape((4, 4, 4))


class HasImageDataStub(SupportsImageData):
    def __init__(self, data: np.ndarray):
        super().__init__()
        self.data = data

    @override
    def __image_data__(self):
        return self.data


class TestSkiaImageBitmap:
    def test_constructor_skia_image(self):
        skia_img = make_skia_image()
        img = SkiaImageBitmap(skia_img)

        assert img.width == 4
        assert img.height == 4
        assert img.data().shape == (4, 4, 4)
        assert np.all(img.data() == red_4x4_pixels)
        assert img.skia_image.colorType() == skia.ColorType.kRGBA_8888_ColorType

    def test_constructor_self(self):
        img1 = SkiaImageBitmap(make_skia_image())
        img2 = SkiaImageBitmap(img1)

        assert img1.skia_image is img2.skia_image, "should not have copied the underlying skia image"
        assert img2.width == 4
        assert img2.height == 4

    def test_constructor_nparray(self):
        img = SkiaImageBitmap(red_4x4_pixels)
        assert img.width == 4
        assert img.height == 4
        assert img.data().shape == (4, 4, 4)
        assert np.all(img.data() == red_4x4_pixels)
        assert img.skia_image.colorType() == skia.ColorType.kRGBA_8888_ColorType

    def test_constructor_image_data(self):
        skia_img = make_skia_image()
        pixels = skia_img.toarray()
        img_data = HasImageDataStub(pixels)

        img = SkiaImageBitmap(img_data)
        assert img.width == 4
        assert img.height == 4
        assert img.data().shape == (4, 4, 4)
        assert np.all(img.data() == pixels)
        assert img.skia_image is not skia_img, "should have a unique skia image"
        assert img.skia_image.colorType() == skia.ColorType.kRGBA_8888_ColorType

    def test_load_str(self):
        src = str(resources.path("resources/red-4x4.png"))
        img = SkiaImageBitmap.load(src)
        assert img.width == 4
        assert img.height == 4
        assert img.data().shape == (4, 4, 4)
        assert np.all(img.data() == red_4x4_pixels)
        assert img.skia_image.colorType() == skia.ColorType.kRGBA_8888_ColorType

    def test_load_path(self):
        src = resources.path("resources/red-4x4.png")
        img = SkiaImageBitmap.load(src)
        assert img.width == 4
        assert img.height == 4
        assert img.data().shape == (4, 4, 4)
        assert np.all(img.data() == red_4x4_pixels)
        assert img.skia_image.colorType() == skia.ColorType.kRGBA_8888_ColorType

    def test_load_encoded_bytes(self):
        encoded = resources.path("resources/red-4x4.png").read_bytes()
        img = SkiaImageBitmap.load(encoded)
        assert img.width == 4
        assert img.height == 4
        assert img.data().shape == (4, 4, 4)
        assert np.all(img.data() == red_4x4_pixels)
        assert img.skia_image.colorType() == skia.ColorType.kRGBA_8888_ColorType

    @pytest.mark.parametrize(("mime_type", "magic"), [("png", "89504E"), ("jpg", "FFD8FF"), ("webp", "52494646")])
    def test_encode(self, mime_type: ImageMIMETypeOrAlias, magic: str):
        img = SkiaImageBitmap(make_skia_image())
        encoded = img.encode(mime_type)
        assert encoded.startswith(bytes.fromhex(magic))

    def test_save(self, tmp_path):
        img = SkiaImageBitmap(make_skia_image())
        dst = tmp_path / "test.png"

        img.save(dst)

        assert dst.exists()
        assert dst.stat().st_size > 0


class TestSkiaCanvas:
    def test_constructor(self):
        canvas = SkiaCanvas(4, 4)
        assert canvas.width == 4
        assert canvas.height == 4

    def test_from_image(self):
        img = SkiaImageBitmap(make_skia_image())
        canvas = SkiaCanvas.from_image(img)

        assert canvas.width == img.width == 4
        assert canvas.height == img.width == 4
        result = canvas.to_image()
        assert np.all(result.data() == red_4x4_pixels)

    def test_image_data(self):
        canvas = SkiaCanvas(4, 4)
        assert np.all(canvas.to_image().data() == trans_black_4x4_pixels)


class TestSkiaCanvasContext:
    # TODO: This test is very incomplete, though SkiaCanvas is well tread in other parts of the codebase. At some point,
    # it makes sense to write more comprehensive tests here or to continue adding tests ad-hoc as we make changes to the
    # skia Canvas implementation.
    def test_rect(self):
        canvas = SkiaCanvas(4, 4)
        ctx = canvas.get_context()

        ctx.fill_style = (1, 0, 0, 1)
        ctx.fill_rect(0, 0, 4, 4)
        assert np.all(canvas.to_image().data() == red_4x4_pixels)

        ctx.clear_rect(0, 0, 4, 4)
        assert np.all(canvas.to_image().data() == trans_black_4x4_pixels)

    def test_css_colors(self):
        canvas = SkiaCanvas(4, 4)
        ctx = canvas.get_context()

        ctx.fill_style = "#F00"
        ctx.fill_rect(0, 0, 4, 4)
        assert np.all(canvas.to_image().data() == red_4x4_pixels)
