# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from collections.abc import Sequence
from dataclasses import dataclass

from glimmer.common.math import Angle, Matrix3, Vec2D, Vec2DLike
from glimmer.vision.camera_pose import CameraPose, HasCameraPose, get_camera_pose
from glimmer.vision.homography import estimate_affine_2d
from glimmer.vision.spatial_transform import SpatialTransform


@dataclass(slots=True, frozen=True, kw_only=True)
class BoardPose:
    """A board's pose describes a board's position and orientation in world space.

    The names of the spaces are chosen to match `CameraPose` and `PlacementPose`'s terminology:

    - **world** space is the physical space where everything is, this represents physical machine coordinates.
    - **board** space is the board's local frame of reference. It's centered on the board's *placement origin*.

    This class keeps track of a single `SpatialTransform`, `world`, which describes how to move between *world* and
    *board* space. This transform essentially encodes the board's position in the world as well as its rotation.

    `BoardPose` can be created in two ways:

    - Using a known position and rotation via `create_from_position_and_rotation()`. This is most useful in testing or
      in the case where you've figured out the board's location and position ahead of time.
    - Using cooresponding points in world and board space via `create_from_corresponding_points()`. This is most useful
      when taking measurements of fiducials and using those to triangle the board. See `BoardPoseMeasurer`.

    `BoardPose` can be combined with one or more `PlacementPose`s to get `BoardPosedPlacements`, which can be used by
    pick and place tasks to find the exact position of placements in world space.
    """

    world: SpatialTransform
    """The matrices describing transformations from world to board space."""

    @classmethod
    def create_from_position_and_rotation(cls, *, position: Vec2DLike, rotation: Angle | None = None):
        """Creates a board pose from basic world position and rotation.

        Rotation is **counter-clockwise**, matching KiCAD, and pivots around the board place origin, which is typically
        at one of the board's corners, usually bottom or top left.
        """
        return cls(
            world=SpatialTransform.create(
                forward=Matrix3.make_rotation(-(rotation or 0)) @ Matrix3.make_translation(position).inverse(),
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

    def board_to_image_transform(self, camera_pose: CameraPose | HasCameraPose) -> SpatialTransform:
        """Returns a `SpatialTransform` for mapping *board* to *image* space.

        Useful for: overlaying board information over snapshots or, by way of the reverse, mapping image pixels to board
        position.

        Essentially a combination of `board -> world -> camera -> image`.
        """
        camera_pose = get_camera_pose(camera_pose)
        return SpatialTransform.create(forward=camera_pose.world_camera.forward @ self.world.reverse)

    def board_to_world(self, v: Vec2DLike) -> Vec2D:
        """Shortcut to `self.world.reverse.map.point()`"""
        return self.world.reverse.map_point(v)

    def world_to_board(self, v: Vec2DLike) -> Vec2D:
        """Shortcut to `self.world.forward.map.point()`"""
        return self.world.forward.map_point(v)

    @property
    def position(self) -> Vec2D:
        """The board pose's position in world space. The position is the local origin (0, 0) mapped to world space."""
        return self.board_to_world((0, 0))

    @property
    def rotation(self) -> Angle:
        """The board pose's total rotation around its local origin."""
        return (self.board_to_world((1, 0)) - self.board_to_world((0, 0))).angle()
