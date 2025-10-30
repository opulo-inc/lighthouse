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
    src = load_coins_image()
    pose0 = src.camera_pose

    img = src.copy()
    img.crop_xywh(100, 100, 100, 100)

    assert img.width == 100
    assert img.height == 100

    # Check the pixel values at the corners
    assert np.all(img.mat[0, 0] == src.mat[100, 100])
    assert np.all(img.mat[99, 0] == src.mat[199, 100])
    assert np.all(img.mat[99, 99] == src.mat[199, 199])
    assert np.all(img.mat[0, 99] == src.mat[100, 199])

    # Check that cropping *also* cropped the camera pose correctly.
    pose1 = img.camera_pose
    assert pose1.image_center == (50, 50)
    assert pose1.pixels_per_mm == pose0.pixels_per_mm

    # The new pose position should be the same as the world position of the center of the crop region.
    assert pose1.position == pose0.image_to_world((150, 150))

    # Likewise, the corners of the cropped image should be the same as the world position of the crop region corners.
    assert pose1.image_to_world((0, 0)).is_close(pose0.image_to_world((100, 100)))
    assert pose1.image_to_world((99, 99)).is_close(pose0.image_to_world((199, 199)))

    assert_images("auto", img)


def test_crop_centered():
    # A contrived case where the image just happens to neatly crop to integers
    img = VisionImage.create(
        201,
        201,
        camera_pose=CameraPose.create_from_known_properties(
            image_size=(201, 201),
            pixels_per_mm=10,
            position=(150, 250),
        ),
    )
    pose0 = img.camera_pose

    img.crop_centered(100, 100)

    assert img.width == 100
    assert img.height == 100

    # Check the adjusted camera pose
    pose1 = img.camera_pose
    assert pose1.image_center == (50, 50)
    assert pose1.pixels_per_mm == pose0.pixels_per_mm

    # Check top-left corner
    assert pose0.image_to_world((50, 50)) == pose1.image_to_world((0, 0))

    # Check bottom-right corner
    assert pose0.image_to_world((149, 149)) == pose1.image_to_world((99, 99))

    # Check center
    assert pose0.image_to_world((99.5, 99.5)) == pose1.image_to_world((49.5, 49.5))

    assert_images("auto", img)


def test_crop_centered_subpixel():
    # A more usual case where the crop can't neatly chop the image on integer boundaries.
    img = VisionImage.create(
        199,
        199,
        camera_pose=CameraPose.create_from_known_properties(
            image_size=(199, 199),
            pixels_per_mm=10,
            position=(150, 250),
        ),
    )
    pose0 = img.camera_pose

    # We expect the crop to start at 49, 49, so setting a pixel value here to check later.
    img.mat[49, 49] = [10, 20, 30, 40]

    img.crop_centered(100, 100)

    assert img.width == 100
    assert img.height == 100

    # Check the expected pixel
    assert np.all(img.mat[0, 0] == [10, 20, 30, 40])

    # Check the adjusted camera pose
    pose1 = img.camera_pose
    assert pose1.image_center == (50, 50)
    assert pose1.pixels_per_mm == pose0.pixels_per_mm

    # This is where things get tricky, since cropping must happen on integer boundaries, but the center can be a
    # subpixel position. The cropped image is therefore quantized, with its top-left corner being rounded down to the
    # nearest integer pixel.

    # Check top-left corner
    assert pose0.image_to_world((49, 49)).is_close(pose1.image_to_world((0, 0)))

    # Check bottom-right corner
    assert pose0.image_to_world((148, 148)).is_close(pose1.image_to_world((99, 99)))

    # Check center
    assert pose0.image_to_world((98.5, 98.5)).is_close(pose1.image_to_world((49.5, 49.5)))
