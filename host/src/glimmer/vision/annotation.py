# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helpers for annotating images using Canvas2d"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from math import ceil
from typing import Literal, Self, cast, override

import numpy as np

from glimmer.common import colormaps
from glimmer.common.canvas2d import (
    Canvas,
    CanvasRenderingContext2D,
    Color,
    GlobalCompositeOperation,
    IImageBitmap,
    ImageBitmap,
    SupportsImageData,
    TextBaseline,
)
from glimmer.common.canvas2d.internals import ImageEncodingWithToImageMixin
from glimmer.common.math import Angle, BBox2D, Matrix3, OBBox2D, Vec2D, Vec2DLike

from .camera_pose import CameraPose
from .image import VisionImage, VisionImageCheckpoint
from .spatial_transform import SpatialTransform


@dataclass(slots=True)
class AnnotationStyles:
    label_font = '16px "Noto Sans", sans-serif'
    label_color: Color = "#FFFFFF"
    label_outline_color: Color = "#000"
    label_outline_thickness = 3

    polyline_thickness: float = 3

    grid_color: Color = "rgb(0% 100% 100% / 30%)"
    grid_thickness: float = 1
    grid_blend: GlobalCompositeOperation = "source-over"

    crosshair_color: Color = "rgb(0% 80% 80% / 90%)"
    crosshair_thickness: float = 3
    crosshair_blend: GlobalCompositeOperation = "source-over"

    rect_thickness: float = 3
    rect_corner_thickness: float = 4
    rect_stroke_alpha: float = 0.8
    rect_fill_alpha: float = 0.1

    arrow_thickness: float = 3
    arrow_arm_length: float = 10
    arrow_outline_color: Color = "#000"
    arrow_outline_thickness: float = 3

    circle_marker_thickness: float = 3
    circle_marker_center_thickness: float = 4
    circle_marker_stroke_alpha: float = 0.8
    circle_marker_fill_alpha: float = 0.1

    reticle_marker_radius: float = 30
    reticle_marker_thickness: float = 3
    reticle_marker_feature_size: float = 5
    reticle_marker_outline_color: Color = "#000"
    reticle_marker_outline_thickness: float = 3

    histogram_colormap: list[str] = field(default_factory=colormaps.isoluminant_blue_pink)
    qualitative_colormap: list[str] = field(default_factory=colormaps.qualitative_light)


type CoordinateSpace = Literal["world", "camera", "image"]
type CoordinateSpaceOrMatrix = CoordinateSpace | Matrix3


class Annotator(ImageEncodingWithToImageMixin):
    canvas: Canvas
    content: CanvasRenderingContext2D
    camera_pose: CameraPose
    width: int
    height: int
    styles: AnnotationStyles

    def __init__(self, src: IImageBitmap | SupportsImageData | Self, *, camera_pose: CameraPose | None = None):
        super().__init__()

        match src:
            case Annotator():
                canvas = src.canvas
                camera_pose = camera_pose or src.camera_pose
            case VisionImage() | VisionImageCheckpoint():
                canvas = Canvas.from_image(src)
                camera_pose = camera_pose or src.camera_pose
            case _:
                canvas = Canvas.from_image(src)

        if camera_pose is None:
            camera_pose = CameraPose.create_passthrough(image_size=(canvas.width, canvas.height))

        self.canvas = canvas
        self.camera_pose = camera_pose
        self.width = self.canvas.width
        self.height = self.canvas.height
        self.styles = AnnotationStyles()
        self.context = self.canvas.get_context()
        self.context.text_baseline = "top"
        self.context.line_cap = "round"
        self.context.line_join = "round"
        self._n = 0

    @classmethod
    def create(
        cls, width: int, height: int, fill: Color = (0, 0, 0, 1), camera_pose: CameraPose | None = None
    ) -> Annotator:
        return cls(
            ImageBitmap.create(width, height, fill=fill),
            camera_pose=camera_pose,
        )

    @override
    def to_image(self) -> IImageBitmap:
        return self.canvas.to_image()

    @property
    def world_camera_matrix(self) -> Matrix3:
        return self.camera_pose.world_camera.forward

    @property
    def camera_matrix(self) -> Matrix3:
        return self.camera_pose.camera.forward

    def matrix_for_space(self, space: CoordinateSpaceOrMatrix):
        match space:
            case Matrix3():
                return space
            case "camera":
                return self.camera_matrix
            case "world":
                return self.world_camera_matrix
            case "image":
                return Matrix3.create_identity()

    def next_qualitative_color(self):
        color = colormaps.nth(self.styles.qualitative_colormap, self._n)
        self._n += 1
        return color

    def darken(self, amount: float):
        self.context.fill_style = (0, 0, 0, amount)
        self.context.fill_rect(0, 0, self.width, self.height)

    def zoom_px(self, scale: float, center: Vec2DLike | None = None):
        src = self.canvas.to_image()
        src_w, src_h = src.width, src.height
        src_w_2, src_h_2 = (src_w / 2), (src_h / 2)

        if center is None:
            center = Vec2D(src_w_2, src_h_2)
        else:
            center = Vec2D.create(center)

        zoom_matrix = (
            Matrix3.create_translation(src_w_2, src_h_2)
            @ Matrix3.create_scale(scale, scale)
            @ Matrix3.create_translation(-center.x, -center.y)
        )

        camera_matrix = self.camera_pose.camera.forward
        camera_matrix = zoom_matrix @ self.camera_matrix

        self.camera_pose = CameraPose.create(
            world=self.camera_pose.world,
            camera=SpatialTransform.create(camera_matrix),
            image_size=self.camera_pose.image_size,
        )

        x, y = zoom_matrix.map_point(0, 0)
        w, h = zoom_matrix.map_point(src_w, src_h) - Vec2D(x, y)
        self.context.reset_transform()
        self.context.clear_rect(0, 0, src.width, src.height)
        self.context.draw_image(src, dx=x, dy=y, dwidth=w, dheight=h)

    def zoom(self, scale: float, center: Vec2DLike, space: CoordinateSpaceOrMatrix):
        matrix = self.matrix_for_space(space)
        center = matrix.map_point(center)
        self.zoom_px(scale=scale, center=center)

    def draw_camera_pose(self):
        # Avoid having the grid be far too dense for low pixels/mm camera spaces
        spacing = 1 if self.camera_pose.pixels_per_mm > 50 else 100
        self.draw_grid(center=(0, 0), spacing=spacing, space="camera")
        self.draw_crosshairs(0, 0, space="camera")

    def draw_label_px(
        self,
        x: float,
        y: float,
        text: str,
        *,
        color: Color | None = None,
        outline_color: Color | None = None,
        outline_thickness: float | None = None,
        font: str | None = None,
        baseline: TextBaseline = "top",
    ):
        self.context.font = font if font else self.styles.label_font
        self.context.text_baseline = baseline
        self.context.stroke_style = outline_color if outline_color else self.styles.label_outline_color
        self.context.line_width = outline_thickness if outline_thickness else self.styles.label_outline_thickness
        self.context.stroke_text(text, x, y)
        self.context.fill_style = color if color else self.styles.label_color
        self.context.fill_text(text, x, y)

    def draw_label(
        self,
        x: float,
        y: float,
        text: str,
        *,
        space: CoordinateSpaceOrMatrix,
        color: Color | None = None,
        font: str | None = None,
        baseline: TextBaseline = "top",
    ):
        matrix = self.matrix_for_space(space)
        x, y = matrix.map_point(x, y)
        self.draw_label_px(x, y, text, color=color, font=font, baseline=baseline)

    def draw_polyline_px(
        self,
        points: Iterable[Vec2DLike],
        *,
        closed: bool = False,
        color: Color | None = None,
        thickness: float | None = None,
    ):
        color = color if color else self.next_qualitative_color()
        thickness = thickness if thickness is not None else self.styles.polyline_thickness

        self.context.line_width = thickness
        self.context.stroke_style = color

        self.context.begin_path()

        points = cast(Iterable[tuple[float, float]], points)

        first_point = None
        for n, point in enumerate(points):
            if n == 0:
                self.context.move_to(*point)
                first_point = point
            else:
                self.context.line_to(*point)

        if closed and first_point is not None:
            self.context.line_to(*first_point)

        self.context.stroke()

    def draw_polyline(
        self,
        points: Iterable[Vec2DLike],
        *,
        space: CoordinateSpaceOrMatrix,
        closed: bool = False,
        color: Color | None = None,
        thickness: float | None = None,
    ):
        matrix = self.matrix_for_space(space)
        mapped_points = matrix.map_points(points)

        self.draw_polyline_px(
            mapped_points,
            closed=closed,
            color=color,
            thickness=thickness,
        )

    def draw_polylines_px(
        self,
        polylines: Iterable[Iterable[Vec2DLike]],
        *,
        closed: bool = False,
        color: Color | None = None,
        thickness: float | None = None,
    ):
        for line in polylines:
            self.draw_polyline_px(line, closed=closed, color=color, thickness=thickness)

    def draw_polylines(
        self,
        polylines: Iterable[Iterable[Vec2DLike]],
        *,
        closed: bool = False,
        space: CoordinateSpaceOrMatrix,
        color: Color | None = None,
        thickness: float | None = None,
    ):
        for line in polylines:
            self.draw_polyline(line, closed=closed, space=space, color=color, thickness=thickness)

    def draw_rect_px(
        self,
        rect: BBox2D | tuple[Vec2DLike, Vec2DLike],
        *,
        label: str | None = None,
        color: Color | None = None,
        thickness: float | None = None,
        corner_thickness: float | None = None,
        stroke_alpha: float | None = None,
        fill_alpha: float | None = None,
    ):
        if not isinstance(rect, BBox2D):
            rect = BBox2D(*rect)

        color = color if color else self.next_qualitative_color()
        thickness = thickness if thickness is not None else self.styles.rect_thickness
        corner_thickness = corner_thickness if corner_thickness is not None else self.styles.rect_corner_thickness
        stroke_alpha = stroke_alpha if stroke_alpha is not None else self.styles.rect_stroke_alpha
        fill_alpha = fill_alpha if fill_alpha is not None else self.styles.rect_fill_alpha

        self.context.line_width = thickness
        self.context.fill_style = color
        self.context.stroke_style = color

        left, top, w, h = rect.left, rect.top, rect.width, rect.height

        self.context.begin_path()
        self.context.global_alpha = fill_alpha
        self.context.fill_rect(left, top, w, h)

        self.context.global_alpha = stroke_alpha
        self.context.stroke_rect(left, top, w, h)

        self.context.begin_path()
        self.context.circle(left, top, corner_thickness)
        self.context.fill()

        self.context.global_alpha = 1
        if label:
            self.draw_label_px(
                left,
                top,
                label,
                color=color,
                baseline="bottom",
            )

    def draw_rect(
        self,
        rect: BBox2D | tuple[Vec2DLike, Vec2DLike],
        *,
        space: CoordinateSpaceOrMatrix,
        label: str | None = None,
        color: Color | None = None,
        thickness: float | None = None,
        corner_thickness: float | None = None,
        stroke_alpha: float | None = None,
        fill_alpha: float | None = None,
    ):
        if not isinstance(rect, BBox2D):
            rect = BBox2D(*rect)

        matrix = self.matrix_for_space(space)
        start, end = matrix.map_points([rect.start, rect.end])
        return self.draw_rect_px(
            rect=BBox2D(start, end),
            label=label,
            color=color,
            thickness=thickness,
            corner_thickness=corner_thickness,
            stroke_alpha=stroke_alpha,
            fill_alpha=fill_alpha,
        )

    def draw_rotated_rect_px(
        self,
        rect: OBBox2D,
        *,
        label: str | None = None,
        color: Color | None = None,
        thickness: float | None = None,
        corner_thickness: float | None = None,
        stroke_alpha: float | None = None,
        fill_alpha: float | None = None,
        reticle: bool = True,
    ):
        return self._draw_rotated_rect_lowlevel(
            center=rect.center,
            size=rect.size,
            direction=rect.rotation,
            corners=rect.corners,
            label=label,
            color=color,
            thickness=thickness,
            corner_thickness=corner_thickness,
            stroke_alpha=stroke_alpha,
            fill_alpha=fill_alpha,
            reticle=reticle,
        )

    def _draw_rotated_rect_lowlevel(
        self,
        *,
        center: Vec2D,
        size: Vec2D,
        corners: Sequence[Vec2D],
        direction: Vec2DLike | Angle,
        label: str | None = None,
        color: Color | None = None,
        thickness: float | None = None,
        corner_thickness: float | None = None,
        stroke_alpha: float | None = None,
        fill_alpha: float | None = None,
        reticle: bool = True,
    ):
        color = color if color else self.next_qualitative_color()
        thickness = thickness if thickness is not None else self.styles.rect_thickness
        corner_thickness = corner_thickness if corner_thickness is not None else self.styles.rect_corner_thickness
        stroke_alpha = stroke_alpha if stroke_alpha is not None else self.styles.rect_stroke_alpha
        fill_alpha = fill_alpha if fill_alpha is not None else self.styles.rect_fill_alpha

        self.context.line_width = thickness
        self.context.fill_style = color
        self.context.stroke_style = color

        start = corners[0]

        self.context.begin_path()
        self.context.polygon(*[(x, y) for x, y in corners])

        self.context.global_alpha = fill_alpha
        self.context.fill()
        self.context.global_alpha = stroke_alpha
        self.context.stroke()

        self.context.begin_path()
        self.context.circle(start.x, start.y, corner_thickness)
        self.context.fill()

        self.context.global_alpha = 1
        if label:
            label_position = BBox2D.from_points(*corners).top_left
            self.draw_label_px(
                label_position.x,
                label_position.y,
                label,
                color=color,
                baseline="bottom",
            )

        if reticle:
            reticle_radius = max(6, max(*size) / 8)
            self.draw_reticle_marker_px(
                position=center,
                direction=direction,
                radius=reticle_radius,
                color=color,
            )

    def draw_rotated_rect(
        self,
        rect: OBBox2D,
        *,
        space: CoordinateSpaceOrMatrix,
        label: str | None = None,
        color: Color | None = None,
        thickness: float | None = None,
        corner_thickness: float | None = None,
        stroke_alpha: float | None = None,
        fill_alpha: float | None = None,
        reticle: bool = True,
    ):
        matrix = self.matrix_for_space(space)
        corners = list(matrix.map_points(rect.corners))
        center = matrix.map_point(rect.center)
        size = Vec2D(matrix.map_radius(rect.size.x), matrix.map_radius(rect.size.y))
        direction = Vec2D(1, 0).rotate(rect.rotation)
        direction = matrix.map_point(center + direction) - center

        return self._draw_rotated_rect_lowlevel(
            center=center,
            size=size,
            direction=rect.rotation,
            corners=corners,
            label=label,
            color=color,
            thickness=thickness,
            corner_thickness=corner_thickness,
            stroke_alpha=stroke_alpha,
            fill_alpha=fill_alpha,
            reticle=reticle,
        )

    def draw_circle_px(
        self,
        x: float,
        y: float,
        radius: float,
        *,
        label: str | None = None,
        color: Color | None = None,
    ):
        color = color if color else self.next_qualitative_color()

        self.context.fill_style = color

        self.context.begin_path()
        self.context.circle(x, y, radius)
        self.context.fill()

        if label:
            self.draw_label_px(
                x + radius * 3 / 4,
                y + radius * 3 / 4,
                label,
                color=color,
            )

    def draw_circle(
        self,
        x: float,
        y: float,
        radius: float,
        *,
        space: CoordinateSpaceOrMatrix,
        label: str | None = None,
        color: Color | None = None,
    ):
        matrix = self.matrix_for_space(space)
        x, y = matrix.map_point(x, y)
        radius = matrix.map_radius(radius)
        return self.draw_circle_px(
            x,
            y,
            radius,
            label=label,
            color=color,
        )

    def draw_circle_marker_px(
        self,
        x: float,
        y: float,
        radius: float,
        *,
        label: str | None = None,
        color: Color | None = None,
        thickness: float | None = None,
        center_thickness: float | None = None,
        stroke_alpha: float | None = None,
        fill_alpha: float | None = None,
    ):
        color = color if color else self.next_qualitative_color()
        thickness = thickness if thickness is not None else self.styles.circle_marker_thickness
        center_thickness = (
            center_thickness if center_thickness is not None else self.styles.circle_marker_center_thickness
        )
        stroke_alpha = stroke_alpha if stroke_alpha is not None else self.styles.circle_marker_stroke_alpha
        fill_alpha = fill_alpha if fill_alpha is not None else self.styles.circle_marker_fill_alpha

        self.context.line_width = thickness
        self.context.fill_style = color
        self.context.stroke_style = color

        self.context.begin_path()
        self.context.circle(x, y, radius)

        self.context.global_alpha = fill_alpha
        self.context.fill()

        self.context.global_alpha = stroke_alpha
        self.context.stroke()

        self.context.begin_path()
        self.context.line_segment(x - radius, y, x + radius, y)
        self.context.line_segment(x, y - radius, x, y + radius)
        self.context.stroke()

        self.context.begin_path()
        self.context.circle(x, y, center_thickness)
        self.context.fill()

        self.context.global_alpha = 1
        if label:
            self.draw_label_px(
                x + radius * 3 / 4,
                y + radius * 3 / 4,
                label,
                color=color,
            )

    def draw_circle_marker(
        self,
        x: float,
        y: float,
        radius: float,
        *,
        space: CoordinateSpaceOrMatrix,
        label: str | None = None,
        color: Color | None = None,
        thickness: float | None = None,
        center_thickness: float | None = None,
        stroke_alpha: float | None = None,
        fill_alpha: float | None = None,
    ):
        matrix = self.matrix_for_space(space)
        x, y = matrix.map_point(x, y)
        radius = matrix.map_radius(radius)
        return self.draw_circle_marker_px(
            x,
            y,
            radius,
            label=label,
            color=color,
            center_thickness=center_thickness,
            stroke_alpha=stroke_alpha,
            thickness=thickness,
            fill_alpha=fill_alpha,
        )

    def draw_crosshairs_px(
        self,
        x: float,
        y: float,
        *,
        color: Color | None = None,
        thickness: float | None = None,
        blend: GlobalCompositeOperation | None = None,
    ):
        w = self.canvas.width
        h = self.canvas.height

        self.context.save()
        self.context.global_composite_operation = blend if blend else self.styles.crosshair_blend
        self.context.line_width = thickness if thickness else self.styles.crosshair_thickness
        self.context.stroke_style = color if color else self.styles.crosshair_color
        self.context.begin_path()
        self.context.line_segment(x, 0, x, h)
        self.context.line_segment(0, y, w, y)
        self.context.stroke()
        self.context.restore()

    def draw_crosshairs(
        self,
        x: float,
        y: float,
        *,
        space: CoordinateSpaceOrMatrix,
        color: Color | None = None,
        thickness: float | None = None,
        blend: GlobalCompositeOperation | None = None,
    ):
        matrix = self.matrix_for_space(space)
        x, y = matrix.map_point(x, y)
        return self.draw_crosshairs_px(
            x,
            y,
            color=color,
            thickness=thickness,
            blend=blend,
        )

    def draw_grid_px(
        self,
        *,
        center: Vec2DLike | None = None,
        spacing: float = 10,
        color: Color | None = None,
        thickness: float | None = None,
        blend: GlobalCompositeOperation | None = None,
    ):
        w = self.canvas.width
        h = self.canvas.height

        if center is None:
            center = Vec2D(w / 2, h / 2)

        cx, cy = Vec2D.create(center)

        h_steps = ceil(w / spacing) // 2
        v_steps = ceil(h / spacing) // 2

        self.context.save()
        self.context.global_composite_operation = blend if blend else self.styles.grid_blend
        self.context.line_width = thickness if thickness else self.styles.grid_thickness
        self.context.stroke_style = color if color else self.styles.grid_color
        self.context.begin_path()

        for n in range(-h_steps, h_steps + 1):
            x = cx + (n * spacing)
            self.context.line_segment(x, 0, x, h)

        for n in range(-v_steps, v_steps + 1):
            y = cy + (n * spacing)
            self.context.line_segment(0, y, w, y)

        self.context.stroke()
        self.context.restore()

    def draw_grid(
        self,
        *,
        space: CoordinateSpaceOrMatrix,
        center: Vec2DLike | None = None,
        spacing: float = 1,
        color: Color | None = None,
        thickness: float | None = None,
        blend: GlobalCompositeOperation | None = None,
    ):
        matrix = self.matrix_for_space(space)
        if center is None:
            center = matrix.map_origin()
        else:
            center = matrix.map_point(center)
        spacing = matrix.map_radius(spacing)

        return self.draw_grid_px(
            center=center,
            spacing=spacing,
            color=color,
            thickness=thickness,
            blend=blend,
        )

    def _shape_arrow(
        self,
        start: Vec2D,
        end: Vec2D,
        arm_length: float | None = None,
    ):
        arm_length = arm_length if arm_length is not None else self.styles.arrow_arm_length

        direction = (end - start).normalized()
        arm = direction.scale(arm_length)
        left_arm = end + arm.rotate(Angle(degrees=-135))
        right_arm = end + arm.rotate(Angle(degrees=135))

        self.context.move_to(*start)
        self.context.line_to(*end)
        self.context.move_to(*left_arm)
        self.context.line_to(*end)
        self.context.line_to(*right_arm)

    def draw_arrow_px(
        self,
        start: Vec2DLike,
        end: Vec2DLike,
        *,
        label: str | None = None,
        arm_length: float | None = None,
        color: Color | None = None,
        thickness: float | None = None,
        outline_color: Color | None = None,
        outline_thickness: float | None = None,
    ):
        color = color if color else self.next_qualitative_color()
        thickness = thickness if thickness is not None else self.styles.arrow_thickness
        arm_length = arm_length if arm_length is not None else self.styles.arrow_arm_length
        outline_color = outline_color if outline_color else self.styles.arrow_outline_color
        outline_thickness = outline_thickness if outline_thickness else self.styles.arrow_outline_thickness

        start = Vec2D.create(start)
        end = Vec2D.create(end)

        self.context.begin_path()
        self._shape_arrow(start=start, end=end, arm_length=arm_length)

        self.context.line_width = thickness + outline_thickness
        self.context.stroke_style = outline_color
        self.context.stroke()

        self.context.line_width = thickness
        self.context.stroke_style = color
        self.context.stroke()

        if label:
            self.draw_label_px(
                start.x,
                start.y,
                label,
                color=color,
            )

    def draw_arrow(
        self,
        start: Vec2DLike,
        end: Vec2DLike,
        *,
        space: CoordinateSpaceOrMatrix,
        label: str | None = None,
        arm_length: float | None = None,
        color: Color | None = None,
        thickness: float | None = None,
        outline_color: Color | None = None,
        outline_thickness: float | None = None,
    ):
        matrix = self.matrix_for_space(space)
        start = matrix.map_point(start)
        end = matrix.map_point(end)

        return self.draw_arrow_px(
            start,
            end,
            label=label,
            arm_length=arm_length,
            color=color,
            thickness=thickness,
            outline_color=outline_color,
            outline_thickness=outline_thickness,
        )

    def draw_reticle_marker_px(
        self,
        *,
        position: Vec2DLike,
        direction: Vec2DLike | Angle,
        radius: float | None = None,
        label: str | None = None,
        feature_size: float | None = None,
        color: Color | None = None,
        thickness: float | None = None,
        outline_color: Color | None = None,
        outline_thickness: float | None = None,
    ):
        color = color if color else self.next_qualitative_color()
        thickness = thickness if thickness is not None else self.styles.reticle_marker_thickness
        radius = radius if radius is not None else self.styles.reticle_marker_radius
        feature_size = feature_size if feature_size is not None else self.styles.reticle_marker_feature_size
        outline_color = outline_color if outline_color is not None else self.styles.reticle_marker_outline_color
        outline_thickness = (
            outline_thickness if outline_thickness is not None else self.styles.reticle_marker_outline_thickness
        )
        ctx = self.context

        position = Vec2D.create(position)
        if not isinstance(direction, Angle):
            direction = Vec2D.create(direction).angle()

        m_r = Matrix3.create_rotation(direction)
        v_xnorm = m_r @ Vec2D(1, 0)
        v_ynorm = m_r @ Vec2D(0, 1)

        # Markers are the points along the segmented crosshairs.
        # The Y axis does not have a directional arrow, its points are:
        #
        #  ●────┼────────────────●   ●──┼──●               ●────┼────●
        # -p4                  -p2  -p1   p1               p3        p4
        #
        # The X axes does have the directional arrow, its points are:
        #
        #  ●────┼────────────────●   ●──┼──●   ●────────────────┼──────>●
        # -p4                  -p2  -p1   p1  p2                        p5
        #
        # The `feature_size` determines the overall "scale" of the crosshair features, 5 is generally fine. The use of
        # `min()` below just ensures that the markers look readable at smaller radii.
        marker_p1 = min(radius, feature_size)
        marker_p2 = min(radius / 2 + 2, feature_size * 3)
        marker_p3 = min(radius, radius - feature_size)
        marker_p4 = min(radius * 1.5, radius + feature_size)
        marker_p5 = min(radius * 2, radius + feature_size * 2)
        arrow_arm_length = min(radius, feature_size * 1.25)

        ctx.save()
        ctx.translate(*position)

        ctx.begin_path()

        # Reticle circle
        ctx.circle(0, 0, radius)

        # Y markers
        ctx.move_to(*(v_ynorm.scale(marker_p1)))
        ctx.line_to(*(v_ynorm.scale(-marker_p1)))  # smallest (inner) marker
        ctx.move_to(*(v_ynorm.scale(marker_p3)))
        ctx.line_to(*(v_ynorm.scale(marker_p4)))  # bottom (short) marker
        ctx.move_to(*(v_ynorm.scale(-marker_p2)))
        ctx.line_to(*(v_ynorm.scale(-marker_p4)))  # top (long) marker

        # X markers
        ctx.move_to(*(v_xnorm.scale(-marker_p1)))
        ctx.line_to(*(v_xnorm.scale(marker_p1)))
        ctx.move_to(*(v_xnorm.scale(-(marker_p3))))
        ctx.line_to(*(v_xnorm.scale(-(marker_p4))))

        # Direction arrow
        v_as = v_xnorm.scale(marker_p2)
        v_ae = v_xnorm.scale(marker_p5)
        self._shape_arrow(v_as, v_ae, arm_length=arrow_arm_length)

        ctx.line_width = thickness + outline_thickness
        ctx.stroke_style = outline_color
        ctx.stroke()

        ctx.line_width = thickness
        ctx.stroke_style = color
        ctx.stroke()

        if label:
            v_l = Vec2D(marker_p4 * 0.8, marker_p4 * 0.8)
            self.draw_label_px(*v_l, text=label, color=color)

        ctx.restore()

    def draw_reticle_marker(
        self,
        *,
        space: CoordinateSpaceOrMatrix,
        position: Vec2DLike,
        direction: Vec2DLike | Angle,
        radius: float | None = None,
        label: str = "",
        feature_size: float | None = None,
        color: Color | None = None,
        thickness: float | None = None,
        outline_color: Color | None = None,
        outline_thickness: float | None = None,
    ):
        matrix = self.matrix_for_space(space)
        position = Vec2D.create(position)
        position_tx = matrix.map_point(position)

        if isinstance(direction, Angle):
            direction = Vec2D(1, 0).rotate(direction)
        else:
            direction = Vec2D.create(direction)

        direction = matrix.map_point(position + direction) - position_tx

        if radius is not None:
            radius = matrix.map_radius(radius)

        self.draw_reticle_marker_px(
            position=position_tx,
            direction=direction,
            radius=radius,
            feature_size=feature_size,
            label=label,
            color=color,
            thickness=thickness,
            outline_color=outline_color,
            outline_thickness=outline_thickness,
        )

    def draw_histogram(
        self,
        histogram: np.ndarray,
        *,
        x: float = 0,
        y: float = 0,
        width: float | None = None,
        height: float | None = None,
        colormap: list[str] | Color | None = None,
    ):
        ctx = self.context
        w = width if width is not None else self.width
        h = height if height is not None else self.height
        colormap = colormap if colormap is not None else self.styles.histogram_colormap

        minima, maxima = np.min(histogram), np.max(histogram)
        num_buckets = len(histogram)

        xs = x + np.interp(np.arange(len(histogram)), [0, num_buckets], [0, w])
        heights = np.interp(histogram.flat, [minima, maxima], [0, h])

        if isinstance(colormap, str | tuple):
            colors = np.repeat([colormap], num_buckets)
        colors = colormaps.map(self.styles.histogram_colormap, histogram.flat)

        bar_w = w / num_buckets
        y += h

        ctx.save()
        for x_n, h_n, color_n in zip(xs, heights, colors, strict=True):
            ctx.fill_style = color_n
            ctx.fill_rect(x_n, y, bar_w, -h_n)
        ctx.restore()
