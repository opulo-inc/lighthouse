# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from functools import cached_property
from typing import override

from glimmer.common.geometry import (
    Angle,
    AngleOrDegrees,
    CameraPose,
    HasCameraPose,
    Matrix3,
    SpatialTransform,
    Vec2,
    Vec2Like,
    homography,
)


@dataclass(frozen=True, kw_only=True)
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

    NOTE: Currently board poses are represented in 2D, meaning that we do not calculate or adjust for any physical
          "skew" caused by the board being slightly non-parallel with the workplane. We also do not track the board's
          Z position, as it *should* be the same as the workplane Z due to the top camera's focal distance.
    """

    world: SpatialTransform = field(repr=False)
    """The matrices describing transformations from world to board space."""

    @classmethod
    def create_empty(cls):
        return cls(world=SpatialTransform(forward=Matrix3.create_identity()))

    @classmethod
    def create_from_position_and_rotation(cls, *, position: Vec2Like, rotation: AngleOrDegrees = 0):
        """Creates a board pose from basic world position and rotation.

        Rotation is **counter-clockwise**, matching KiCAD, and pivots around the board place origin, which is typically
        at one of the board's corners, usually bottom or top left.
        """
        rotation = -Angle(degrees=rotation)
        return cls(
            world=SpatialTransform(
                forward=Matrix3.create_rotation(rotation) @ Matrix3.create_translation(position).inverse(),
            )
        )

    @classmethod
    def create_from_corresponding_points(
        cls,
        *,
        world_points: Sequence[Vec2],
        board_points: Sequence[Vec2],
    ):
        """Creates a board pose by estimating the homography between a set of cooresponding world and board points."""
        affine = homography.estimate_affine_transform(src_points=world_points, dst_points=board_points)

        return cls(
            world=SpatialTransform(affine),
        )

    @cached_property
    def world_position(self) -> Vec2:
        """The board pose's position in world space. The position is the local origin (0, 0) mapped to world space."""
        return self.board_to_world((0, 0))

    @cached_property
    def world_rotation(self) -> Angle:
        """The board pose's total rotation around its local origin."""
        return (self.board_to_world((1, 0)) - self.board_to_world((0, 0))).angle()

    def board_to_image_transform(self, camera_pose: CameraPose | HasCameraPose) -> SpatialTransform:
        """Returns a `SpatialTransform` for mapping *board* to *image* space.

        Useful for: overlaying board information over captured images or, by way of the reverse, mapping image pixels to
        board position.

        Essentially a combination of `board -> world -> camera -> image`.
        """
        camera_pose = CameraPose.ensure_camera_pose(camera_pose)
        return SpatialTransform(forward=camera_pose.world_camera.forward @ self.world.reverse)

    def board_to_world(self, v: Vec2Like) -> Vec2:
        """Shortcut to `self.world.reverse.map.point()`"""
        return self.world.reverse.map_point(v)

    def world_to_board(self, v: Vec2Like) -> Vec2:
        """Shortcut to `self.world.forward.map.point()`"""
        return self.world.forward.map_point(v)

    @override
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(position={self.world_position::s}, rotation={self.world_rotation::sh}, matrix={self.world.forward::s})"
