# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from collections.abc import Sequence
from dataclasses import dataclass

from glimmer.common.canvas2d.types import Color
from glimmer.common.math import Angle, Matrix3, Vec2D, Vec2DLike
from glimmer.vision.annotation import Annotator
from glimmer.vision.camera_pose import CameraPose
from glimmer.vision.homography import estimate_affine_2d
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

    def board_to_image_transform(self, camera_pose: CameraPose) -> SpatialTransform:
        """Returns a `SpatialTransform` for mapping *board* to *image* space.

        Useful for: overlaying board information over snapshots or, by way of the reverse, mapping image pixels to board
        position.

        Essentially a combination of `board -> world -> camera -> image`.
        """
        return SpatialTransform.create(forward=camera_pose.world_camera.forward @ self.world.reverse)

    def board_to_world(self, v: Vec2DLike) -> Vec2D:
        """Shortcut to `self.world.reverse.map.point()`"""
        return self.world.reverse.map_point(v)

    def world_to_board(self, v: Vec2DLike) -> Vec2D:
        """Shortcut to `self.world.forward.map.point()`"""
        return self.world.forward.map_point(v)

    def annotate_placement(
        self,
        *,
        location: Vec2D,
        rotation_deg: float,
        annotator: Annotator,
        camera_pose: CameraPose,
        label: str = "",
        marker_size: float = 0.2,
        thickness: float = 3,
        outline_color: Color = "#000",
        crosshair_color: Color = "#f0f",
        crosshair_size: float = 2,
        arrow_color: Color = "#ff0",
        arrow_size: float = 0.2,
        label_color: Color = "#fff",
    ):
        """Helper to annotate a placement on an image.

        This draws a crosshair and reticle over the placement's location and an orientation arrow.
        """
        b2i = self.board_to_image_transform(camera_pose).forward
        translation_m3 = Matrix3.make_translation(location)
        orientation_m3 = Matrix3.make_rotation_deg(rotation_deg)
        local_m3 = b2i @ translation_m3 @ orientation_m3
        local_center = local_m3 @ Vec2D(0, 0)

        outline_thickness = thickness + 4
        marker_radius = (local_center - local_m3 @ Vec2D(marker_size, 0)).magnitude()

        ctx = annotator.context

        # Orientation arrow
        ctx.begin_path()
        ctx.move_to(*local_center)
        ctx.line_to(*(local_m3 @ Vec2D(crosshair_size, 0)))
        ctx.move_to(*(local_m3 @ Vec2D(crosshair_size - arrow_size, -arrow_size)))
        ctx.line_to(*(local_m3 @ Vec2D(crosshair_size, 0)))
        ctx.line_to(*(local_m3 @ Vec2D(crosshair_size - arrow_size, +arrow_size)))
        ctx.line_width = outline_thickness
        ctx.stroke_style = outline_color
        ctx.stroke()
        ctx.line_width = thickness
        ctx.stroke_style = arrow_color
        ctx.stroke()

        # Crosshairs & marker
        ctx.begin_path()
        ctx.move_to(*(local_m3 @ Vec2D(-crosshair_size, 0)))
        ctx.line_to(*local_center)
        ctx.move_to(*(local_m3 @ Vec2D(0, -crosshair_size)))
        ctx.line_to(*(local_m3 @ Vec2D(0, crosshair_size)))
        ctx.circle(*local_center, radius=marker_radius)
        ctx.line_width = outline_thickness
        ctx.stroke_style = outline_color
        ctx.stroke()
        ctx.line_width = thickness
        ctx.stroke_style = crosshair_color
        ctx.stroke()

        # Label
        label_px = local_center + Vec2D(marker_radius, marker_radius)
        ctx.font = annotator.styles.label_font
        ctx.stroke_style = outline_color
        ctx.stroke_text(label, *label_px)
        ctx.fill_style = label_color
        ctx.fill_text(label, *label_px)
