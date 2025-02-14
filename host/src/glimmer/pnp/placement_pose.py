# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import Any, Literal, Self

from glimmer.common.canvas2d.types import Color
from glimmer.common.math import Matrix3, Vec2D
from glimmer.common.math.angle import Angle
from glimmer.common.math.vec2d import Vec2DLike
from glimmer.pnp.board_pose import BoardPose
from glimmer.vision.annotation import Annotator
from glimmer.vision.camera_pose import CameraPose, HasCameraPose, get_camera_pose
from glimmer.vision.spatial_transform import SpatialTransform

from .placement_info import PlacementInfo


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

    info: PlacementInfo

    board: SpatialTransform
    """Matrices describing transformations from world to board space"""

    local: SpatialTransform
    """Matrices describing transformations from board to local space"""

    board_local: SpatialTransform
    """Matrices describing transformations from world to local space, a combination of `board` and `local`."""

    def __init__(self, info: PlacementInfo, *, board_pose: BoardPose | SpatialTransform):
        super().__init__()
        self.info = info

        if isinstance(board_pose, BoardPose):
            self.board = board_pose.world
        else:
            self.board = board_pose

        self.local = SpatialTransform.create(
            forward=Matrix3.make_rotation(-self.rotation) @ Matrix3.make_translation(self.position).inverse()
        )

        self.board_local = SpatialTransform.create(forward=self.local.forward @ self.board.forward)

    @classmethod
    def create(
        cls,
        *,
        position: Vec2DLike | None = None,
        rotation: float | None,
        board_pose: BoardPose | SpatialTransform,
        **kwargs,
    ) -> Self:
        """Creates a placement pose from `position`, `rotation`, and a `board_pose`.

        This is a shortcut for creating a pose without needing to make a `PlacementInfo` first. Keyword arguments are
        passed on to `PlacementInfo()`.
        """
        position = Vec2D.create(position or (0, 0))
        rotation = rotation if rotation is not None else 0

        info_kwargs: dict[str, Any] = (
            dict(
                reference="",
                value="",
                package="",
                side="top",
                position=position,
                rotation=rotation,
            )
            | kwargs
        )

        info = PlacementInfo(**info_kwargs)

        return cls(info=info, board_pose=board_pose)

    @property
    def position(self) -> Vec2D:
        return self.info.position

    @property
    def rotation(self) -> Angle:
        return Angle.from_degrees(self.info.rotation)

    def world_to_local(self, v: Vec2DLike) -> Vec2D:
        """Maps a point from world to local space."""
        return self.board_local.forward.map_point(v)

    def local_to_world(self, v: Vec2DLike) -> Vec2D:
        """Maps a point from local to world space."""
        return self.board_local.reverse.map_point(v)

    def board_to_local(self, v: Vec2DLike) -> Vec2D:
        """Maps a point from board to local space."""
        return self.local.forward.map_point(v)

    def local_to_board(self, v: Vec2DLike) -> Vec2D:
        """Maps a point from local to board space."""
        return self.local.reverse.map_point(v)

    def world_position(self):
        return self.board_local.reverse.map_origin()

    def placement_to_image_transform(self, camera_pose: HasCameraPose | CameraPose) -> SpatialTransform:
        camera_pose = get_camera_pose(camera_pose)
        b2p = camera_pose.world_camera.forward @ self.board_local.reverse
        return SpatialTransform.create(forward=b2p)

    def draw(
        self,
        *,
        annotator: Annotator,
        color: Color | None = None,
        radius: float = 1,
        label: Literal["ref", "position", "full"] | None = "full",
    ):
        p2i = self.placement_to_image_transform(
            camera_pose=annotator.camera_pose,
        )

        match label:
            case "ref":
                label_txt = self.info.reference
            case "position":
                label_txt = f"{self.position.x:0.2f}, {self.position.y:0.2f}, {self.rotation.degrees:0.1f}°"
            case "full":
                label_txt = f"{self.info.reference}\n{self.info.value}\n{self.position.x:0.2f}, {self.position.y:0.2f}, {self.rotation.degrees:0.1f}°"
            case _:
                label_txt = ""

        annotator.draw_reticle_marker(
            space=p2i.forward,
            position=Vec2D(0, 0),
            direction=Vec2D(1, 0),
            radius=radius,
            label=label_txt,
            color=color,
        )
