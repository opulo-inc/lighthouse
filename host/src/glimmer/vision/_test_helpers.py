# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from typing import Literal

from glimmer.common import resources
from glimmer.common.math import Vec2D

from .camera_transform import CameraTransform
from .filters import adjust_gamma, rescale_intensity
from .image import VisionImage


def load_fiducial_img():
    return VisionImage.load(resources.path("v3/top-camera/misc/fiducial.webp"))


def load_nozzle_img():
    return VisionImage.load(resources.path("v3/bottom-camera/nozzles/n045/snapshot-n-6-x-241.891-y-211.564.webp"))


def load_nozzle_mark_img():
    return VisionImage.load(resources.path("v3/top-camera/misc/nozzle-mark-n045.webp"))


def create_top_camera_transform(src: VisionImage):
    return CameraTransform.create_from_known_properties(
        image_size=(src.width, src.height),
        pixels_per_mm=76.80001966080503,
    )


def create_bottom_camera_transform(src: VisionImage, *, world_location: Vec2D | None = None):
    return CameraTransform.create_from_known_properties(
        image_size=(src.width, src.height),
        pixels_per_mm=30.424999237060547,
        world_location=world_location or Vec2D(100, 100),
    )


def mangle_image(
    img: VisionImage,
    method: Literal["none", "darken", "lighten", "rescale-bright", "rescale-dark", "deep-fry"],
    amount: float = 0.5,
) -> VisionImage:
    match method:
        case "none":
            return img
        case "darken":
            return adjust_gamma(img, gamma=1 + amount)
        case "lighten":
            return adjust_gamma(img, gamma=1 - amount)
        case "rescale-bright":
            return rescale_intensity(img, out_range=(int(255 * amount), 255))
        case "rescale-dark":
            return rescale_intensity(img, out_range=(0, int(255 * (1 - amount))))
        case "deep-fry":
            return VisionImage.load(img.encode("image/jpeg", quality=0.025 + (1 - amount) * 0.05))
    raise ValueError
