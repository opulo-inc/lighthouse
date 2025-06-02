# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common import resources
from glimmer.common.geometry import Angle, CameraPose, Matrix3, SpatialTransform, Vec2
from glimmer.vision.image import VisionImage

from .board_pose import BoardPose
from .placement_pose import PlacementPose
from .position_file import PositionFileItem, load_position_file


def create_position_file_items() -> dict[str, PositionFileItem]:
    return load_position_file(resources.datasets_path("placement-data/ftp-top.pos"))


def create_placement_poses(board_pose: BoardPose | None = None):
    items = create_position_file_items()
    return {
        k: PlacementPose(
            reference=v.reference,
            local_position=v.position,
            local_rotation=Angle(degrees=v.rotation),
            board_pose=board_pose,
        )
        for k, v in items.items()
    }


def create_board_pose():
    """A "real" board pose taken from an FTP board.

    | Ref    | Board position       | World position                         |
    |--------|----------------------|----------------------------------------|
    | FID1   | 62.5, 5.0            | 392.6531779939056, 230.00601113438037  |
    | FID2   | 12.5, 70.0           | 344.0139989795349, 295.70628550237035  |
    | FID3   | 62.5, 70.0           | 394.0349752982979, 294.93364914219643  |
    """
    return BoardPose(
        world=SpatialTransform(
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


def create_camera_pose(position: Vec2 | None = None):
    if position is None:
        position = Vec2(392.655, 229.996)
    return CameraPose.create_from_camera_matrix(
        camera_matrix=Matrix3(elements=(76.8, 0, 640, 0, -76.8, 360, 0, 0, 1)),
        position=position,
        image_size=(1280, 720),
    )


def create_fiducial_image():
    return VisionImage.load(
        resources.path("v3/top-camera/ftp/fid-1-x-392.655-y-229.996.webp"),
        camera_pose=create_camera_pose(),
    )
