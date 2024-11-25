# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/
from typing import override

import cv2
import numpy as np
import pytest

from glimmer.common.canvas2d import EncodedImageFormat, IHasImageData, ImageBitmap
from glimmer.common.testing import resources

from .opencv_image_bitmap import OpenCVImageBitmap


def make_cv_img() -> cv2.typing.MatLike:
    return cv2.imread(str(resources.path("resources/red-4x4.png")))


trans_black_4x4_pixels = np.array([[0, 0, 0, 0] * 16], dtype=np.uint8).reshape((4, 4, 4))
red_4x4_pixels = np.array([[255, 0, 0, 255] * 16], dtype=np.uint8).reshape((4, 4, 4))


class HasImageDataStub(IHasImageData):
    def __init__(self, data: np.ndarray):
        super().__init__()
        self.data = data

    @override
    def __image_data__(self):
        return self.data


class TestOpenCVImageBitmap:
    def test_constructor_opencv_mat(self):
        cv_img = make_cv_img()
        img = OpenCVImageBitmap(cv_img)
        assert img.width == 4
        assert img.height == 4
        assert img.colorspace == "BGR"
        assert img.mat.shape == (4, 4, 3), "should have loaded in BGR format"
        assert img.mat is cv_img, "should not have copied the cv mat"

    def test_constructor_self(self):
        img1 = OpenCVImageBitmap(make_cv_img())
        img2 = OpenCVImageBitmap(img1)
        assert img1.mat is img2.mat, "should not have copied the underlying mat"
        assert img2.width == 4
        assert img2.height == 4
        assert img2.colorspace == "BGR"

    def test_constructor_nparray(self):
        img = OpenCVImageBitmap(red_4x4_pixels)
        assert img.width == 4
        assert img.height == 4
        assert img.colorspace == "RGBA"
        assert img.data().shape == (4, 4, 4)
        assert np.all(img.data() == red_4x4_pixels)

    def test_constructor_image_data(self):
        img_data = HasImageDataStub(red_4x4_pixels)
        img = OpenCVImageBitmap(img_data)
        assert img.width == 4
        assert img.height == 4
        assert img.colorspace == "RGBA"
        assert img.data().shape == (4, 4, 4)
        assert np.all(img.data() == red_4x4_pixels)

    def test_load_str(self):
        src = str(resources.path("resources/red-4x4.png"))
        img = OpenCVImageBitmap.load(src)
        assert img.width == 4
        assert img.height == 4
        assert img.colorspace == "BGR"
        assert img.mat.shape == (4, 4, 3)
        assert np.all(img.data() == red_4x4_pixels)

    def test_load_path(self):
        src = resources.path("resources/red-4x4.png")
        img = OpenCVImageBitmap.load(src)
        assert img.width == 4
        assert img.height == 4
        assert img.colorspace == "BGR"
        assert img.mat.shape == (4, 4, 3)
        assert np.all(img.data() == red_4x4_pixels)

    def test_load_encoded_bytes(self):
        encoded = resources.path("resources/red-4x4.png").read_bytes()
        img = OpenCVImageBitmap.load(encoded)
        assert img.width == 4
        assert img.height == 4
        assert img.colorspace == "BGR"
        assert img.mat.shape == (4, 4, 3)
        assert np.all(img.data() == red_4x4_pixels)

    @pytest.mark.parametrize(("format", "magic"), [("png", "89504E"), ("jpg", "FFD8FF"), ("webp", "52494646")])
    def test_encode(self, format: EncodedImageFormat, magic: str):  # noqa: A002
        img = OpenCVImageBitmap(make_cv_img())
        encoded = img.encode(format)
        assert encoded.startswith(bytes.fromhex(magic))

    def test_save(self, tmp_path):
        img = OpenCVImageBitmap(make_cv_img())
        dst = tmp_path / "test.png"
        img.save(dst)
        assert dst.exists()
        assert dst.stat().st_size > 0

    def test_colorspace_conversion(self):
        cv_img = make_cv_img()
        img = OpenCVImageBitmap(cv_img)

        assert img.colorspace == "BGR"

        # Converting to same colorspace
        img.to_bgr()
        assert img.colorspace == "BGR"
        assert img.mat is cv_img

        # Converting to new space
        img.to_grayscale()
        assert img.colorspace == "GRAY"
        assert img.mat.shape == (4, 4)
        assert img.mat is not cv_img

        img.to_bgr()
        assert img.colorspace == "BGR"
        assert img.mat.shape == (4, 4, 3)

        img.to_rgba()
        assert img.colorspace == "RGBA"
        assert img.mat.shape == (4, 4, 4)

    def test_from_canvas_image_bitmap(self):
        canvas_img = ImageBitmap.load(resources.path("resources/red-4x4.png"))
        cv_img = OpenCVImageBitmap(canvas_img)
        assert np.all(cv_img.data() == red_4x4_pixels)

    def test_to_canvas_image_bitmap(self):
        cv_img = OpenCVImageBitmap.load(resources.path("resources/red-4x4.png"))
        canvas_img = ImageBitmap(cv_img)
        assert np.all(canvas_img.data() == red_4x4_pixels)
