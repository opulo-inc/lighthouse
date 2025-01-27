# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common import resources
from glimmer.common.math import Vec2D
from glimmer.common.math.matrix3 import Matrix3
from glimmer.common.testing.image_diff import assert_images
from glimmer.vision.camera_pose import CameraPose
from glimmer.vision.image import VisionImage
from glimmer.vision.spatial_transform import SpatialTransform

from .board_pose import BoardPose
from .placement_info import PlacementInfo
from .placements import annotate_placement


def make_reference_board_pose():
    """A "real" board pose taken from an FTP board.

    | Ref    | Board location       | World location |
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


def make_reference_camera_pose(location: Vec2D):
    return CameraPose.create_from_camera_matrix(
        camera_matrix=Matrix3(elements=(76.8, 0, 640, 0, -76.8, 360, 0, 0, 1)),
        position=location,
        image_size=(1280, 720),
    )


def test_annotate_placement():
    camera_pose = make_reference_camera_pose(Vec2D(392.655, 229.996))
    img = VisionImage.load(
        resources.path("v3/top-camera/ftp/fid-1-x-392.655-y-229.996.webp"),
        camera_pose=camera_pose,
    )
    board_pose = make_reference_board_pose()

    ann = annotate_placement(
        img=img,
        board_pose=board_pose,
        placement=PlacementInfo(
            reference="FID1",
            value="Fiducial",
            package="Fiducial_1mm_Mask3mm",
            position=Vec2D(62.5000, 5.0000),
            rotation=45,
            side="top",
        ),
        color="#0fc",
    )

    assert_images("auto", ann)
