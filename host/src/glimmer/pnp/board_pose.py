# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from collections.abc import Sequence
from dataclasses import dataclass

from glimmer.common.math import Angle, Matrix3, Vec2D, Vec2DLike
from glimmer.vision.camera_pose import CameraPose
from glimmer.vision.homography import estimate_affine_2d
from glimmer.vision.image import VisionImage
from glimmer.vision.spatial_transform import SpatialTransform


@dataclass(slots=True, frozen=True, kw_only=True)
class BoardPose:
    world: SpatialTransform
    """The matrices describing transformations from world to board space."""

    @classmethod
    def create_from_position_and_rotation(cls, *, position: Vec2DLike, rotation: Angle | None = None):
        """Creates a board pose from basic world location and rotation.

        Rotation pivots around the board place origin, which is typically at one of the board's corners, usually bottom
        left.
        """
        return cls(
            world=SpatialTransform.create(
                forward=Matrix3.make_rotation(rotation or 0) @ Matrix3.make_translation(position).inverse(),
            )
        )

    @classmethod
    def create_from_corresponding_points(
        cls,
        *,
        world_points: Sequence[Vec2D],
        board_points: Sequence[Vec2D],
    ):
        """Creates a board pose by estimating the homography between a set of cooresponding world and board points."""
        estimated = estimate_affine_2d(src_points=world_points, dst_points=board_points)
        return cls(
            world=estimated,
        )

    def board_to_image_transform(self, img_or_camera_pose: VisionImage | CameraPose) -> SpatialTransform:
        """Returns a `SpatialTransform` for mapping *board* to *image* space.

        Useful for: overlaying board information over snapshots or, by way of the reverse, mapping image pixels to board
        position.

        Essentially a combination of `board -> world -> camera -> image`.
        """
        pose = img_or_camera_pose.camera_pose if isinstance(img_or_camera_pose, VisionImage) else img_or_camera_pose
        return SpatialTransform.create(forward=pose.world_camera.forward @ self.world.reverse)

    def board_to_world(self, v: Vec2DLike) -> Vec2D:
        """Shortcut to `self.world.reverse.map.point()`"""
        return self.world.reverse.map_point(v)

    def world_to_board(self, v: Vec2DLike) -> Vec2D:
        """Shortcut to `self.world.forward.map.point()`"""
        return self.world.forward.map_point(v)
