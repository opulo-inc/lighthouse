# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common import resources
from glimmer.common.math import Vec2D, Vec2DLike

from .camera_pose import CameraPose
from .image import VisionImage


def load_coins_image():
    src = resources.read_image("images/coins.jpg")
    pose = CameraPose.create_from_known_properties(
        position=Vec2D(100, 100),
        image_size=(src.width, src.height),
        pixels_per_mm=10,
    )
    return VisionImage(src, camera_pose=pose)


def load_fiducial_img():
    img = VisionImage.load(resources.path("v3/top-camera/misc/fiducial.webp"))
    img.camera_pose = create_top_camera_pose(img)
    return img


def load_nozzle_img():
    img = VisionImage.load(resources.path("v3/bottom-camera/nozzles/n045/snapshot-n-6-x-241.891-y-211.564.webp"))
    img.camera_pose = create_bottom_camera_pose(img)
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


def load_camera_pose_from_tomldata(tomldata: dict, **kwargs):
    if "camera" in tomldata:
        tomldata = tomldata["camera"]

    if "world_position" in tomldata:
        kwargs.setdefault("position", Vec2D.create(tomldata["world_position"]))

    kwargs.setdefault("image_size", tuple(tomldata["image_size"]))
    kwargs.setdefault("pixels_per_mm", tomldata["pixels_per_mm"])
    kwargs.setdefault("flip_y", tomldata["flip_y"])

    return CameraPose.create_from_known_properties(**kwargs)
