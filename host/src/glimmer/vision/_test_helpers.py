# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from glimmer.common import resources
from glimmer.common.math import Vec2D

from .camera_space import CameraSpace
from .image import VisionImage


def load_fiducial_img():
    return VisionImage.load(resources.path("v3/top-camera/misc/fiducial.webp"))


def load_nozzle_img():
    return VisionImage.load(resources.path("v3/bottom-camera/nozzles/n045/snapshot-n-6-x-241.891-y-211.564.webp"))


def load_nozzle_mark_img():
    return VisionImage.load(resources.path("v3/top-camera/misc/nozzle-mark-n045.webp"))


def create_top_camera_space(src: VisionImage):
    return CameraSpace.create_from_known_properties(
        image_size=(src.width, src.height),
        pixels_per_mm=76.80001966080503,
    )


def create_bottom_camera_space(src: VisionImage, *, world_location: Vec2D | None = None):
    return CameraSpace.create_from_known_properties(
        image_size=(src.width, src.height),
        pixels_per_mm=30.424999237060547,
        world_location=world_location or Vec2D(100, 100),
    )
