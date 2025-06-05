# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import math
import os
from typing import override

import numpy as np
import pytest
import skia

from glimmer.common import resources
from glimmer.common.testing.image_diff import assert_images

from .skia import (
    SkiaCanvas,
    SkiaImageBitmap,
    _force_rgba,  # pyright: ignore[reportPrivateUsage],
    measure_text,
)
from .types import ImageMIMETypeOrAlias, SupportsImageData, TextBaseline


def red_4x4_path():
    return resources.path("red-4x4.png")


def create_skia_image():
    img = skia.Image.open(os.fspath(red_4x4_path()))
    img = _force_rgba(img)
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
        skia_img = create_skia_image()
        img = SkiaImageBitmap(skia_img)

        assert img.width == 4
        assert img.height == 4
        assert img.data().shape == (4, 4, 4)
        assert np.all(img.data() == red_4x4_pixels)
        assert img.skia_image.colorType() == skia.ColorType.kRGBA_8888_ColorType

    def test_constructor_skia_image_n32(self):
        # Tests creating an image from an SkImage that has an BGR/N32 colortype instead of the expected RGBA_8888 type.
        skia_img = skia.Image.open(os.fspath(red_4x4_path()))
        skia_img = skia_img.convert(colorType=skia.kBGRA_8888_ColorType, colorSpace=skia.ColorSpace.MakeSRGB())

        img = SkiaImageBitmap(skia_img)

        assert img.width == 4
        assert img.height == 4
        assert np.all(img.data() == red_4x4_pixels)
        assert img.skia_image.colorType() == skia.ColorType.kRGBA_8888_ColorType

    def test_constructor_self(self):
        img1 = SkiaImageBitmap(create_skia_image())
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
        skia_img = create_skia_image()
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
        src = str(red_4x4_path())
        img = SkiaImageBitmap.load(src)
        assert img.width == 4
        assert img.height == 4
        assert img.data().shape == (4, 4, 4)
        assert np.all(img.data() == red_4x4_pixels)
        assert img.skia_image.colorType() == skia.ColorType.kRGBA_8888_ColorType

    def test_load_path(self):
        src = red_4x4_path()
        img = SkiaImageBitmap.load(src)
        assert img.width == 4
        assert img.height == 4
        assert img.data().shape == (4, 4, 4)
        assert np.all(img.data() == red_4x4_pixels)
        assert img.skia_image.colorType() == skia.ColorType.kRGBA_8888_ColorType

    def test_load_encoded_bytes(self):
        encoded = red_4x4_path().read_bytes()
        img = SkiaImageBitmap.load(encoded)
        assert img.width == 4
        assert img.height == 4
        assert img.data().shape == (4, 4, 4)
        assert np.all(img.data() == red_4x4_pixels)
        assert img.skia_image.colorType() == skia.ColorType.kRGBA_8888_ColorType

    @pytest.mark.parametrize(("mime_type", "magic"), [("png", "89504E"), ("jpg", "FFD8FF"), ("webp", "52494646")])
    def test_encode(self, mime_type: ImageMIMETypeOrAlias, magic: str):
        img = SkiaImageBitmap(create_skia_image())
        encoded = img.encode(mime_type)
        assert encoded.startswith(bytes.fromhex(magic))

    def test_save(self, tmp_path):
        img = SkiaImageBitmap(create_skia_image())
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
        img = SkiaImageBitmap(create_skia_image())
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

    def test_arc(self):
        canvas = SkiaCanvas(100, 100)
        ctx = canvas.get_context()
        ctx.line_width = 2

        ctx.begin_path()
        ctx.arc(50, 50, 40, 0, 2 * math.pi)
        ctx.stroke_style = (1, 0, 0, 1)
        ctx.stroke()

        ctx.begin_path()
        ctx.arc(50, 50, 35, 0, math.pi)
        ctx.stroke_style = (1, 1, 0, 1)
        ctx.stroke()

        ctx.begin_path()
        ctx.arc(50, 50, 35, 0, math.pi, counterclockwise=True)
        ctx.stroke_style = (1, 0, 1, 1)
        ctx.stroke()

        ctx.begin_path()
        ctx.move_to(25, 0)
        ctx.arc_to(100, 50, 25, 100, 30)
        ctx.line_to(25, 100)
        ctx.stroke_style = (0, 0, 1, 1)
        ctx.stroke()

        # NOTE: Higher tolerance here since this can vary a bit by platform.
        assert_images("auto", canvas, tolerance=500)

    def test_css_colors(self):
        canvas = SkiaCanvas(4, 4)
        ctx = canvas.get_context()

        ctx.fill_style = "#F00"
        ctx.fill_rect(0, 0, 4, 4)
        assert np.all(canvas.to_image().data() == red_4x4_pixels)

    def test_text(self):
        canvas = SkiaCanvas(500, 500)
        ctx = canvas.get_context()
        ctx.text_baseline = "top"

        # Styles and fallbacks
        text = "Hello, world! °⍉ℝ²³💜"
        ctx.fill_style = "#F0F"
        ctx.font = "20px sans"
        ctx.fill_text(text, 0, 0)
        ctx.fill_style = "#FF0"
        ctx.font = "bold 20px sans"
        ctx.fill_text(text, 0, 25)
        ctx.fill_style = "#0FF"
        ctx.font = "italic 20px sans"
        ctx.fill_text(text, 0, 50)
        ctx.fill_style = "#00F"
        ctx.font = "italic light 20px sans"
        ctx.fill_text(text, 0, 75)
        ctx.fill_style = "#FFF"

        # Multiple lines with alignment
        ctx.font = "20px sans"
        ctx.fill_style = "#F0F"
        ctx.text_align = "left"
        ctx.fill_text("multiple\nlines\nleft", 0, 100)
        ctx.fill_style = "#FF0"
        ctx.text_align = "center"
        ctx.fill_text("multiple\nlines\ncenter", canvas.width / 2, 100)
        ctx.fill_style = "#0FF"
        ctx.text_align = "right"
        ctx.fill_text("multiple\nlines\nright", canvas.width, 100)

        # Baselines
        ctx.font = "30px sans"
        ctx.text_align = "left"
        ctx.fill_style = "#FFF"
        ctx.stroke_style = "#0FF"
        ctx.line_width = 1.5

        baselines: list[TextBaseline] = ["top", "alphabetic", "bottom"]
        for n, baseline in enumerate(baselines):
            y = 220 + (n * 80)
            text = f"Hamburgevons ({baseline})"
            ctx.text_baseline = baseline
            ctx.fill_text(text, 0, y)

            ctx.begin_path()
            ctx.move_to(0, y)
            ctx.line_to(canvas.width, y)
            ctx.stroke()

        # NOTE: Tolerance is set pretty high because text rendering varies a lot by platform.
        assert_images("auto", canvas, tolerance=1000)


class TestTextMetrics:
    def test_measure_text_helper(self):
        metrics = measure_text("hello, world", font="16px sans")
        assert metrics.width > 0
        assert metrics.height > 0
