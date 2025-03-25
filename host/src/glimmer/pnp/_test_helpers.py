# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/
# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common import resources
from glimmer.common.geometry import Matrix3, Vec2D
from glimmer.vision.camera_pose import CameraPose
from glimmer.vision.image import VisionImage
from glimmer.vision.spatial_transform import SpatialTransform

from .board_pose import BoardPose
from .placement_info import load_placement_file


def load_reference_placements():
    return load_placement_file(resources.datasets_path("placement-data/ftp-top.pos"))


def create_reference_board_pose():
    """A "real" board pose taken from an FTP board.

    | Ref    | Board position       | World position                         |
    |--------|----------------------|----------------------------------------|
    | FID1   | 62.5, 5.0            | 392.6531779939056, 230.00601113438037  |
    | FID2   | 12.5, 70.0           | 344.0139989795349, 295.70628550237035  |
    | FID3   | 62.5, 70.0           | 394.0349752982979, 294.93364914219643  |
    """
    return BoardPose(
        world=SpatialTransform.create(
            forward=Matrix3(
                (
                    0.9992523759785175,
                    -0.02126632492691416,
                    -324.9682281987607,
                    0.015458536161344034,
                    1.000785435701434,
                    -231.25651008836792,
                    0.0,
                    0.0,
                    1.0,
                )
            )
        )
    )


def create_reference_camera_pose(position: Vec2D | None = None):
    if position is None:
        position = Vec2D(392.655, 229.996)
    return CameraPose.create_from_camera_matrix(
        camera_matrix=Matrix3(elements=(76.8, 0, 640, 0, -76.8, 360, 0, 0, 1)),
        position=position,
        image_size=(1280, 720),
    )


def load_fid1_reference_image():
    return VisionImage.load(
        resources.path("v3/top-camera/ftp/fid-1-x-392.655-y-229.996.webp"),
        camera_pose=create_reference_camera_pose(),
    )
