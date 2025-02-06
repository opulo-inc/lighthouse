# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from typing import Literal

from glimmer.common import resources
from glimmer.common.math import Vec2D, Vec2DLike

from .camera_pose import CameraPose
from .filters import adjust_gamma, rescale_intensity
from .image import VisionImage


def load_fiducial_img():
    img = VisionImage.load(resources.path("v3/top-camera/misc/fiducial.webp"))
    img.camera_pose = create_top_camera_pose(img)
    return img


def load_nozzle_img():
    img = VisionImage.load(resources.path("v3/bottom-camera/nozzles/n045/snapshot-n-6-x-241.891-y-211.564.webp"))
    img.camera_pose = create_bottom_camera_pose(img)
    return img


def load_nozzle_mark_img():
    img = VisionImage.load(resources.path("v3/top-camera/misc/nozzle-mark-n045.webp"))
    img.camera_pose = create_top_camera_pose(img)
    return img


def create_top_camera_pose(src: VisionImage, *, position: Vec2DLike | None = None):
    return CameraPose.create_from_known_properties(
        image_size=(src.width, src.height),
        pixels_per_mm=76.80001966080503,
        position=position,
    )


def create_bottom_camera_pose(src: VisionImage, *, position: Vec2DLike | None = None):
    return CameraPose.create_from_known_properties(
        image_size=(src.width, src.height),
        pixels_per_mm=30.424999237060547,
        position=position,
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
            return VisionImage.load(
                img.encode("image/jpeg", quality=0.025 + (1 - amount) * 0.05),
                camera_pose=img.camera_pose,
            )
    raise ValueError


def load_camera_pose_from_tomldata(tomldata: dict, **kwargs):
    if "camera" in tomldata:
        tomldata = tomldata["camera"]

    if "world_position" in tomldata:
        kwargs.setdefault("position", Vec2D.create(tomldata["world_position"]))

    kwargs.setdefault("image_size", tuple(tomldata["image_size"]))
    kwargs.setdefault("pixels_per_mm", tomldata["pixels_per_mm"])
    kwargs.setdefault("flip_y", tomldata["flip_y"])

    return CameraPose.create_from_known_properties(**kwargs)
