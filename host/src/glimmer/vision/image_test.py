# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import override

import cv2
import numpy as np
import pytest

from glimmer.common import resources
from glimmer.common.canvas2d import ImageBitmap, ImageMIMETypeOrAlias, SupportsImageData
from glimmer.common.geometry import CameraPose
from glimmer.common.testing.image_diff import assert_images

from ._test_helpers import load_coins_image
from .image import VisionImage


def red_4x4_path():
    return resources.path("images/red-4x4.png")


def create_cv_image() -> cv2.typing.MatLike:
    mat = cv2.imread(str(red_4x4_path()))
    assert mat is not None
    return mat


trans_black_4x4_pixels = np.array([[0, 0, 0, 0] * 16], dtype=np.uint8).reshape((4, 4, 4))
red_4x4_pixels = np.array([[255, 0, 0, 255] * 16], dtype=np.uint8).reshape((4, 4, 4))


class HasImageDataStub(SupportsImageData):
    def __init__(self, data: np.ndarray):
        super().__init__()
        self.data = data

    @override
    def __image_data__(self):
        return self.data


def test_constructor_opencv_mat():
    cv_img = create_cv_image()
    img = VisionImage(cv_img)
    assert img.width == 4
    assert img.height == 4
    assert img.colorspace == "BGR"
    assert img.mat.shape == (4, 4, 3), "should have loaded in BGR format"
    assert img.mat is cv_img, "should not have copied the cv mat"


def test_constructor_self():
    img1 = VisionImage(create_cv_image())
    img2 = VisionImage(img1)
    assert img1.mat is img2.mat, "should not have copied the underlying mat"
    assert img2.width == 4
    assert img2.height == 4
    assert img2.colorspace == "BGR"


def test_constructor_nparray():
    img = VisionImage(red_4x4_pixels)
    assert img.width == 4
    assert img.height == 4
    assert img.colorspace == "RGBA"
    assert img.data().shape == (4, 4, 4)
    assert np.all(img.data() == red_4x4_pixels)


def test_constructor_image_data():
    img_data = HasImageDataStub(red_4x4_pixels)
    img = VisionImage(img_data)
    assert img.width == 4
    assert img.height == 4
    assert img.colorspace == "RGBA"
    assert img.data().shape == (4, 4, 4)
    assert np.all(img.data() == red_4x4_pixels)


def test_load_str():
    src = str(red_4x4_path())
    img = VisionImage.load(src)
    assert img.width == 4
    assert img.height == 4
    assert img.colorspace == "BGR"
    assert img.mat.shape == (4, 4, 3)
    assert np.all(img.data() == red_4x4_pixels)


def test_load_path():
    src = red_4x4_path()
    img = VisionImage.load(src)
    assert img.width == 4
    assert img.height == 4
    assert img.colorspace == "BGR"
    assert img.mat.shape == (4, 4, 3)
    assert np.all(img.data() == red_4x4_pixels)
    assert img.name == src.name


def test_load_path_error():
    with pytest.raises(OSError, match="does-not-exist.png"):
        VisionImage.load("does-not-exist.png")


def test_load_encoded_bytes():
    encoded = red_4x4_path().read_bytes()
    img = VisionImage.load(encoded)
    assert img.width == 4
    assert img.height == 4
    assert img.colorspace == "BGR"
    assert img.mat.shape == (4, 4, 3)
    assert np.all(img.data() == red_4x4_pixels)


def test_load_encoded_bytes_error():
    with pytest.raises(OSError, match="bytes"):
        VisionImage.load(bytes([0, 0, 0]))


@pytest.mark.parametrize(("mime_type", "magic"), [("png", "89504E"), ("jpg", "FFD8FF"), ("webp", "52494646")])
def test_encode(mime_type: ImageMIMETypeOrAlias, magic: str):
    img = VisionImage(create_cv_image())
    encoded = img.encode(mime_type)
    assert encoded.startswith(bytes.fromhex(magic))


def test_save_without_ulid(tmp_path):
    img = VisionImage(create_cv_image())
    dst = tmp_path / "test.png"
    img.save(dst, unique=False)
    assert dst.exists()
    assert dst.stat().st_size > 0


def test_save_with_ulid(tmp_path):
    img = VisionImage(create_cv_image())
    dst = tmp_path / "test.png"
    img.save(dst)

    real_dst = list(tmp_path.glob("*.png")).pop()
    assert real_dst.exists()
    assert real_dst.stat().st_size > 0


def test_save_rgb(tmp_path):
    # Check that saving an RGB image writes channels in the correct order, as OpenCV is picky about this.
    img = VisionImage(red_4x4_pixels)

    assert img.colorspace == "RGBA"

    dst = tmp_path / "test.png"
    img.save(dst, unique=False)

    loaded = ImageBitmap.load(dst)

    assert np.all(loaded.data() == img.data())


def test_colorspace_conversion():
    cv_img = create_cv_image()
    img = VisionImage(cv_img)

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


def test_from_canvas_image_bitmap():
    canvas_img = ImageBitmap.load(red_4x4_path())
    cv_img = VisionImage(canvas_img)
    assert np.all(cv_img.data() == red_4x4_pixels)


def test_to_canvas_image_bitmap():
    img = VisionImage.load(red_4x4_path())
    canvas_img = ImageBitmap(img)
    assert np.all(canvas_img.data() == red_4x4_pixels)


def test_crop():
    img = load_coins_image()
    pose0 = img.camera_pose = CameraPose.create_passthrough(image_size=(img.width, img.height))
    img.crop_xywh(100, 100, 100, 100)

    assert img.width == 100
    assert img.height == 100

    # Check that cropping *also* cropped the camera pose correctly.
    pose1 = img.camera_pose

    # The new pose position should be the same as the world position of the center of the crop region.
    assert pose1.position == pose0.image_to_world((150, 150))
    # Likewise, the corners of the cropped image should be the same as the world position of the crop region corners.
    assert pose1.image_to_world((0, 0)) == pose0.image_to_world((100, 100))
    assert pose1.image_to_world((100, 100)) == pose0.image_to_world((200, 200))

    assert_images("auto", img)
