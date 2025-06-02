# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from copy import replace
from dataclasses import dataclass
from functools import cached_property
from typing import Literal

from glimmer.common.geometry import Angle, CameraPose, HasCameraPose, Matrix3, SpatialTransform, Vec2, Vec2Like
from glimmer.vision import Annotator, ColorOrAuto

from .board_pose import BoardPose


@dataclass(kw_only=True, frozen=True)
class PlacementPose:
    """A placement's pose describes a placement's position and orientation in world, board, local, and (optionally)
    image space.

    The names of the spaces are chosen to match `CameraPose` and `BoardPose`'s terminology:

    - **world** space is the physical space where everything is, this represents physical machine coordinates.
    - **board** space is essentially a `BoardPose` that describes the location of placements relative to the board
      origin as well as how the board is positioned and oriented in world space.
    - **local** space is the placement's local frame of reference, its origin is centered on the placement's position
      and it's rotated to match the placement's orientation.
    - **image** space is the pixel coordinate space for images captured by the camera.

    This class holds several `SpatialTransforms` to describe how to move between these spaces:

    - `board` for *world* to *board* space.
    - `local` for *board* to *local* space.
    - `board_local` for *world* to *local* space, a combination of `board` and `local`.
    - `placement_to_image_transform()` for going from *local* to *image* space, requires a `CameraPose`.

    The most critically useful part of this class is `world_position`, which is used by `PickAndPlace` and friends to
    know where to find a placement in machine coordinates.
    """

    reference: str
    local_position: Vec2
    local_rotation: Angle
    board_pose: BoardPose | None = None

    def with_board_pose(self, board_pose: BoardPose):
        """Creates a copy of this placement with the given board pose"""
        if self.board_pose is board_pose:
            return self
        return replace(self, board_pose=board_pose)

    @cached_property
    def board(self) -> SpatialTransform:
        """Matrices describing transformations from world to board space"""
        return (
            self.board_pose.world
            if self.board_pose is not None
            else SpatialTransform(forward=Matrix3.create_identity())
        )

    @cached_property
    def local(self) -> SpatialTransform:
        """Matrices describing transformations from board to local space"""
        return SpatialTransform(
            forward=Matrix3.create_rotation(-self.local_rotation)
            @ Matrix3.create_translation(self.local_position).inverse()
        )

    @cached_property
    def board_local(self) -> SpatialTransform:
        """Matrices describing transformations from world to local space, a combination of `board` and `local`."""
        return SpatialTransform(forward=self.local.forward @ self.board.forward)

    @property
    def world_position(self) -> Vec2:
        return self.board_local.reverse.map_origin()

    @property
    def world_rotation(self) -> Angle:
        return self.board_local.reverse.map_direction(Angle(degrees=0))

    def world_to_local(self, v: Vec2Like) -> Vec2:
        """Maps a point from world to local space."""
        return self.board_local.forward.map_point(v)

    def local_to_world(self, v: Vec2Like) -> Vec2:
        """Maps a point from local to world space."""
        return self.board_local.reverse.map_point(v)

    def board_to_local(self, v: Vec2Like) -> Vec2:
        """Maps a point from board to local space."""
        return self.local.forward.map_point(v)

    def local_to_board(self, v: Vec2Like) -> Vec2:
        """Maps a point from local to board space."""
        return self.local.reverse.map_point(v)

    def placement_to_image_transform(self, camera_pose: HasCameraPose | CameraPose) -> SpatialTransform:
        camera_pose = CameraPose.ensure_camera_pose(camera_pose)
        b2p = camera_pose.world_camera.forward @ self.board_local.reverse
        return SpatialTransform(forward=b2p)

    def draw(
        self,
        *,
        annotator: Annotator,
        color: ColorOrAuto = "auto",
        radius: float = 1,
        label: Literal["ref", "position", "full"] | str | None = "full",
    ):
        p2i = self.placement_to_image_transform(
            camera_pose=annotator.camera_pose,
        )

        match label:
            case "ref":
                label_txt = self.reference
            case "position":
                label_txt = (
                    f"{self.local_position.x:0.2f}, {self.local_position.y:0.2f}, {self.local_rotation.degrees:0.1f}°"
                )
            case "full":
                label_txt = f"{self.reference}\n{self.local_position.x:0.2f}, {self.local_position.y:0.2f}, {self.local_rotation.degrees:0.1f}°"
            case _:
                label_txt = label

        annotator.draw_reticle_marker(
            space=p2i.forward,
            position=Vec2(0, 0),
            direction=Vec2(1, 0),
            radius=radius,
            label=label_txt,
            color=color,
        )
