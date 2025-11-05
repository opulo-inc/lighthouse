# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helpers for annotating images using Canvas2d"""

from __future__ import annotations

import dataclasses
import math
from collections.abc import Iterable
from dataclasses import dataclass
from types import EllipsisType
from typing import Literal, Self, Unpack, override

import numpy as np

from glimmer.common import canvas2d, colormaps
from glimmer.common.canvas2d import (
    Canvas,
    CanvasRenderingContext2D,
    Color,
    GlobalCompositeOperation,
    IImageBitmap,
    ImageBitmap,
    SupportsImageData,
    TextAlign,
    TextBaseline,
)
from glimmer.common.canvas2d.internals import ImageEncodingWithToImageMixin
from glimmer.common.geometry import (
    Angle,
    AngleOrDegrees,
    BBox2,
    CameraPose,
    Circle,
    Matrix3,
    OBBox2,
    SpatialTransform,
    Vec2,
    Vec2Like,
)

from .drawing import Drawing, DrawingKw
from .image import VisionImage
from .save_helpers import log_image_save, make_image_filename
from .timeline import Checkpoint

type ColorOrAuto = Color | Literal["auto", "last"]


@dataclass(slots=True, frozen=False)
class AnnotationStyles:
    label_font: str = 'bold 16px "Noto Sans", sans-serif'
    label_color: Color = "#FFFFFF"
    label_outline_color: Color = "#000"
    label_outline_thickness = 3

    polyline_thickness: float = 3

    camera_scale_ruler_color = "rgb(0% 100% 100%)"
    camera_scale_ruler_thickness = 2
    camera_scale_ruler_outline_color = "#000"
    camera_scale_ruler_outline_thickness = 2

    grid_color: Color = "rgb(0% 100% 100% / 30%)"
    grid_thickness: float = 1
    grid_blend: GlobalCompositeOperation = "source-over"

    crosshair_color: Color = "rgb(0% 80% 80% / 90%)"
    crosshair_thickness: float = 2
    crosshair_blend: GlobalCompositeOperation = "source-over"

    rect_thickness: float = 3
    rect_fill_alpha: float = 0.1

    arrow_thickness: float = 3
    arrow_arm_length: float = 10
    arrow_outline_color: Color = "#000"
    arrow_outline_thickness: float = 1

    circle_thickness: float = 3
    circle_fill_alpha: float = 0.1

    reticle_radius: float = 30
    reticle_thickness: float = 3
    reticle_feature_size: float = 5
    reticle_outline_color: Color = "#000"
    reticle_outline_thickness: float = 2

    histogram_colormap: list[str] = dataclasses.field(default_factory=colormaps.isoluminant_blue_pink)
    qualitative_colormap: list[str] = dataclasses.field(default_factory=colormaps.qualitative_light)


type CoordinateSpace = Literal["world", "camera", "image"]
type CoordinateSpaceOrMatrix = CoordinateSpace | Matrix3 | None


class Annotator(ImageEncodingWithToImageMixin):
    canvas: Canvas
    content: CanvasRenderingContext2D
    camera_pose: CameraPose
    width: int
    height: int
    styles: AnnotationStyles
    drawing: Drawing
    last_qualitative_color: Color

    def __init__(self, src: IImageBitmap | SupportsImageData | Self, *, camera_pose: CameraPose | None = None):
        super().__init__()

        match src:
            case Annotator():
                canvas = Canvas.from_image(src.canvas)
                camera_pose = camera_pose or src.camera_pose
            case VisionImage() | Checkpoint():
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
        self.last_qualitative_color = "#fff"
        self.context = self.canvas.get_context()
        self.context.text_baseline = "top"
        self.context.line_cap = "round"
        self.context.line_join = "round"
        self._n = 0

        self.drawing = Drawing(self.context)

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

    @override
    def save(self, filename: canvas2d.FSPathLike, quality: float | None = None, *, unique: bool = True):
        filename = make_image_filename(filename, unique=unique)
        super().save(filename=filename, quality=quality)
        log_image_save(filename)

    @property
    def world_camera_matrix(self) -> Matrix3:
        return self.camera_pose.world_camera.forward

    @property
    def camera_matrix(self) -> Matrix3:
        return self.camera_pose.camera.forward

    def matrix_for_space(self, space: CoordinateSpaceOrMatrix) -> Matrix3:
        match space:
            case Matrix3():
                return space
            case "camera":
                return self.camera_matrix
            case "world":
                return self.world_camera_matrix
            case "image":
                return Matrix3.create_identity()
            case None:
                return Matrix3.create_identity()

    def next_qualitative_color(self):
        self.last_qualitative_color = color = colormaps.nth(self.styles.qualitative_colormap, self._n)
        self._n += 1
        return color

    #
    # General image manipulation (darken, zoom, etc.)
    #

    def darken(self, amount: float):
        self.context.fill_style = (0, 0, 0, amount)
        self.context.fill_rect(0, 0, self.width, self.height)

    def zoom_px(self, scale: float, center: Vec2Like | None = None) -> Matrix3:
        src = self.canvas.to_image()
        src_w, src_h = src.width, src.height
        src_cx, src_cy = (src_w / 2), (src_h / 2)

        center = Vec2(center or (src_cx, src_cy))

        zoom_matrix = (
            Matrix3.create_translation(src_cx, src_cy)
            @ Matrix3.create_scale(scale, scale)
            @ Matrix3.create_translation(-center.x, -center.y)
        )

        camera_matrix = self.camera_pose.camera.forward
        camera_matrix = zoom_matrix @ self.camera_matrix

        self.camera_pose = CameraPose.create(
            world=self.camera_pose.world,
            camera=SpatialTransform(camera_matrix),
            image_size=self.camera_pose.image_size,
        )

        x, y = zoom_matrix.map_point(0, 0)
        w, h = zoom_matrix.map_point(src_w, src_h) - Vec2(x, y)

        self.context.reset_transform()
        self.context.image_smoothing_enabled = False
        self.context.clear_rect(0, 0, src.width, src.height)
        self.context.draw_image(src, dx=x, dy=y, dwidth=w, dheight=h)

        return zoom_matrix

    def zoom(self, scale: float, center: Vec2Like, space: CoordinateSpaceOrMatrix) -> Matrix3:
        matrix = self.matrix_for_space(space)
        center = matrix.map_point(center)
        return self.zoom_px(scale=scale, center=center)

    #
    # Routines for drawing images on top of the image
    #

    def draw_posed_image(
        self,
        image: VisionImage | Checkpoint,
        *,
        blend: GlobalCompositeOperation = "source-over",
        alpha: float = 1,
        smoothing: bool = False,
    ):
        """Draws an image, positioning it using its world-space coordinates.

        Returns the transformation matrix to go from `image`'s pixel coordinate space to the annotator's pixel
        coordinate space.
        """

        # TODO: It might make sense for this logic to live in CameraPose or VisionImage if this sort of thing is needed
        # in other places.
        src_pose = image.camera_pose
        dst_pose = self.camera_pose

        src_image_to_world = src_pose.world_camera.reverse
        dst_world_to_image = dst_pose.world_camera.forward

        dst_to_src = dst_world_to_image @ src_image_to_world

        context = self.drawing.context
        context.save()

        context.transform(*dst_to_src.to_affine())

        context.global_alpha = alpha
        context.global_composite_operation = blend
        context.image_smoothing_enabled = smoothing

        context.draw_image(image)

        context.restore()

        return dst_to_src

    #
    # Routines for drawing simple shapes, thin wrappers over Drawing.
    #

    def _process_drawing_kw(self, kw: DrawingKw, space: CoordinateSpaceOrMatrix = None) -> DrawingKw:
        if space is not None:
            kw["transform"] = self.matrix_for_space(space)

        # If both stroke and fill are set to auto/last, make sure they get set to the same color.
        if kw.get("fill_color") == "last" and kw.get("stroke_color") == "last":
            kw["fill_color"] = kw["stroke_color"] = self.last_qualitative_color
        if kw.get("fill_color") == "auto" and kw.get("stroke_color") == "auto":
            kw["fill_color"] = kw["stroke_color"] = self.next_qualitative_color()

        if kw.get("fill_color") == "auto":
            kw["fill_color"] = self.next_qualitative_color()
        if kw.get("fill_color") == "last":
            kw["fill_color"] = self.last_qualitative_color
        if kw.get("stroke_color") == "auto":
            kw["stroke_color"] = self.next_qualitative_color()
        if kw.get("stroke_color") == "last":
            kw["stroke_color"] = self.last_qualitative_color

        return kw

    def draw_circle(
        self,
        x: float,
        y: float,
        radius: float,
        *,
        space: CoordinateSpaceOrMatrix = None,
        **kw: Unpack[DrawingKw],
    ):
        kw.setdefault("stroke_color", "auto")
        kw.setdefault("thickness", self.styles.circle_thickness)
        kw = self._process_drawing_kw(kw, space=space)

        self.drawing.draw_circle(
            x,
            y,
            radius,
            **kw,
        )

    def draw_circles(
        self,
        circles: Iterable[tuple[float, float, float]] | np.ndarray,
        *,
        space: CoordinateSpaceOrMatrix = None,
        **kw: Unpack[DrawingKw],
    ):
        for circle in circles:
            self.draw_circle(*circle, space=space, **kw)

    def draw_rect(
        self,
        rect: BBox2 | tuple[Vec2Like, Vec2Like],
        *,
        space: CoordinateSpaceOrMatrix = None,
        **kw: Unpack[DrawingKw],
    ):
        kw.setdefault("stroke_color", "auto")
        kw.setdefault("thickness", self.styles.rect_thickness)
        kw = self._process_drawing_kw(kw, space=space)

        self.drawing.draw_rect(
            rect,
            **kw,
        )

    def draw_rects(
        self,
        rects: Iterable[BBox2 | tuple[Vec2Like, Vec2Like]],
        *,
        space: CoordinateSpaceOrMatrix = None,
        **kw: Unpack[DrawingKw],
    ):
        for rect in rects:
            self.draw_rect(rect, space=space, **kw)

    def draw_rotated_rect(
        self,
        rect: OBBox2,
        *,
        space: CoordinateSpaceOrMatrix = None,
        **kw: Unpack[DrawingKw],
    ):
        kw.setdefault("stroke_color", "auto")
        kw.setdefault("thickness", self.styles.rect_thickness)
        kw = self._process_drawing_kw(kw, space=space)

        self.drawing.draw_rotated_rect(
            rect,
            **kw,
        )

    def draw_rotated_rects(
        self,
        rects: Iterable[OBBox2],
        *,
        space: CoordinateSpaceOrMatrix = None,
        **kw: Unpack[DrawingKw],
    ):
        for rect in rects:
            self.draw_rotated_rect(rect, space=space, **kw)

    def draw_polyline(
        self,
        points: Iterable[Vec2Like] | np.ndarray,
        *,
        closed: bool = False,
        space: CoordinateSpaceOrMatrix = None,
        **kw: Unpack[DrawingKw],
    ):
        kw.setdefault("stroke_color", "auto")
        kw.setdefault("thickness", self.styles.polyline_thickness)
        kw = self._process_drawing_kw(kw, space=space)

        self.drawing.draw_polyline(
            points,
            closed=closed,
            **kw,
        )

    def draw_polylines(
        self,
        polylines: Iterable[Iterable[Vec2Like]] | np.ndarray,
        *,
        closed: bool = False,
        space: CoordinateSpaceOrMatrix = None,
        **kw: Unpack[DrawingKw],
    ):
        for line in polylines:
            self.draw_polyline(line, closed=closed, space=space, **kw)

    def draw_crosshairs(
        self,
        x: float,
        y: float,
        *,
        radius: float | EllipsisType = ...,
        space: CoordinateSpaceOrMatrix = None,
        color: ColorOrAuto | EllipsisType = ...,
        direction: Vec2Like | AngleOrDegrees | None = None,
        **kw: Unpack[DrawingKw],
    ):
        radius = radius if radius is not ... else max(self.canvas.width, self.canvas.height)
        if color is ...:
            color = self.styles.crosshair_color
        if color == "auto":
            color = self.next_qualitative_color()

        kw.setdefault("thickness", self.styles.crosshair_thickness)
        kw.setdefault("stroke_color", color)
        kw = self._process_drawing_kw(kw, space=space)

        self.drawing.draw_crosshairs(x, y, radius, direction=direction, **kw)

    def draw_grid(
        self,
        *,
        space: CoordinateSpaceOrMatrix = None,
        center: Vec2Like | EllipsisType = ...,
        spacing: float = 10,
        color: Color | EllipsisType = ...,
        thickness: float | EllipsisType = ...,
    ):
        matrix = self.matrix_for_space(space)

        kw = DrawingKw(
            thickness=self.styles.grid_thickness if thickness is ... else thickness,
            stroke_color=self.styles.grid_color if color is ... else color,
        )
        kw = self._process_drawing_kw(kw, space=matrix)

        if center is ...:
            center = matrix.map_origin()

        self.drawing.draw_grid(center=center, spacing=spacing, **kw)

    #
    # Specialized drawing routines
    #

    def draw_label(
        self,
        x: float,
        y: float,
        text: str,
        *,
        space: CoordinateSpaceOrMatrix = None,
        font: str | None = None,
        color: Color | EllipsisType | None = ...,
        outline_color: Color | EllipsisType | None = ...,
        outline_thickness: float | EllipsisType = ...,
        baseline: TextBaseline = "top",
        align: TextAlign = "left",
    ):
        kw = DrawingKw(
            thickness=0,
            stroke_color=None,
            fill_color=self.styles.label_color if color is ... or color is None else color,
            fill_alpha=1,
            outline_color=self.styles.label_outline_color if outline_color is ... else outline_color,
            outline_thickness=self.styles.label_outline_thickness if outline_thickness is ... else outline_thickness,
        )
        kw = self._process_drawing_kw(kw, space=space)

        font = font if font else self.styles.label_font
        self.drawing.draw_text(
            x=x,
            y=y,
            text=text,
            font=font,
            baseline=baseline,
            align=align,
            **kw,
        )

    def draw_camera_pose(self):
        # Avoid having the grid be far too dense for low pixels/mm camera spaces
        spacing = 1 if self.camera_pose.pixels_per_mm > 50 else 100

        self.draw_grid(center=(0, 0), spacing=spacing, space="camera")
        self.draw_crosshairs(0, 0, space="camera")

    def draw_camera_scale_ruler(self):
        color = self.styles.camera_scale_ruler_color
        thickness = self.styles.camera_scale_ruler_thickness
        outline_color = self.styles.camera_scale_ruler_outline_color
        outline_thickness = self.styles.camera_scale_ruler_outline_thickness

        matrix = self.matrix_for_space(space="camera")

        origin = matrix.inverse().map_point(15, 20)
        matrix = matrix.translate(origin)

        kw = DrawingKw(
            fill_color=None,
            stroke_color=color,
            thickness=thickness,
            outline_color=outline_color,
            outline_thickness=outline_thickness,
        )
        kw = self._process_drawing_kw(kw, space=matrix)

        steps = 2

        points = []
        for n in range(steps):
            points.append((n, 0))
            points.append((n, 0.1))
            points.append((n, 0))

        self.drawing.draw_polyline(points, closed=False, **kw)

        for n in range(steps):
            x, y = matrix.map_point(n, 0)
            self.draw_label(
                x,
                y + 3,
                text=f"{n}",
                align="center",
                color=color,
                outline_color=outline_color,
            )

        x, y = matrix.map_point(steps - 1, 0)
        self.draw_label(
            x + 6,
            y + 3,
            text="mm",
            align="left",
            color=color,
            outline_color=outline_color,
        )

    def draw_histogram(
        self,
        histogram: np.ndarray,
        *,
        x: float = 0,
        y: float = 0,
        width: float | EllipsisType = ...,
        height: float | EllipsisType = ...,
        colormap: list[str] | Color | EllipsisType = ...,
    ):
        if colormap is ...:
            colormap = self.styles.histogram_colormap
        self.drawing.draw_histogram(histogram, x=x, y=y, width=width, height=height, colormap=colormap)

    #
    # Routines for drawing "markers", shapes that mark and optionally label specific parts of an image.
    #

    def draw_circle_marker(
        self,
        x: float,
        y: float,
        radius: float,
        *,
        space: CoordinateSpaceOrMatrix = None,
        label: str | None = None,
        color: ColorOrAuto = "auto",
        thickness: float | EllipsisType = ...,
        fill_alpha: float | EllipsisType = ...,
    ):
        circle = Circle(x, y, radius)
        matrix = self.matrix_for_space(space)

        if color == "auto":
            color = self.next_qualitative_color()

        fill_kw = DrawingKw(
            fill_color=color,
            fill_alpha=self.styles.circle_fill_alpha if fill_alpha is ... else fill_alpha,
        )
        fill_kw = self._process_drawing_kw(fill_kw, space=matrix)
        with self.drawing.draw_context(fill_kw) as (ctx, _):
            ctx.circle(x, y, radius)

        stroke_kw = DrawingKw(
            thickness=self.styles.circle_thickness if thickness is ... else thickness,
            stroke_color=color,
        )
        stroke_kw = self._process_drawing_kw(stroke_kw, space=matrix)
        with self.drawing.draw_context(stroke_kw) as (ctx, _):
            ctx.circle(x, y, radius)
            ctx.line_segment(x - radius, y, x + radius, y)
            ctx.line_segment(x, y - radius, x, y + radius)

        if label:
            # Screen space coordinates
            x1, y1, radius1 = circle.transform(matrix)
            self.draw_label(
                x1 + radius1 * 3 / 4,
                y1 + radius1 * 3 / 4,
                label,
                color=stroke_kw.get("stroke_color"),
            )

    def draw_rect_marker(
        self,
        rect: BBox2 | tuple[Vec2Like, Vec2Like],
        *,
        space: CoordinateSpaceOrMatrix | None = None,
        label: str | None = None,
        color: ColorOrAuto = "auto",
        thickness: float | EllipsisType = ...,
        fill_alpha: float | EllipsisType = ...,
    ):
        matrix = self.matrix_for_space(space)

        if not isinstance(rect, BBox2):
            rect = BBox2(*rect)

        kw = DrawingKw(
            thickness=self.styles.rect_thickness if thickness is ... else thickness,
            fill_color=color,
            fill_alpha=self.styles.rect_fill_alpha if fill_alpha is ... else fill_alpha,
            stroke_color=color,
        )
        kw = self._process_drawing_kw(kw, space=matrix)

        self.drawing.draw_rect(rect, **kw)

        if label:
            rect1 = rect.transform(matrix)
            self.draw_label(
                rect1.left,
                rect1.top,
                label,
                color=kw.get("stroke_color"),
                baseline="bottom",
            )

    def draw_rotated_rect_marker(
        self,
        rect: OBBox2,
        *,
        space: CoordinateSpaceOrMatrix = None,
        label: str | None = None,
        color: ColorOrAuto = "auto",
        thickness: float | EllipsisType = ...,
        fill_alpha: float | EllipsisType = ...,
        reticle: bool = True,
    ):
        matrix = self.matrix_for_space(space)

        kw = DrawingKw(
            thickness=self.styles.rect_thickness if thickness is ... else thickness,
            fill_color=color,
            fill_alpha=self.styles.rect_fill_alpha if fill_alpha is ... else fill_alpha,
            stroke_color=color,
        )
        kw = self._process_drawing_kw(kw, space=matrix)

        self.drawing.draw_rotated_rect(rect, **kw)

        rect1 = rect.transform(matrix)

        bb = rect1.bbox2
        size = rect1.size
        center = rect1.center
        direction = rect.rotation.direction()
        direction = matrix.map_point(rect.center + direction) - center

        if reticle:
            reticle_radius = max(6, max(*size) / 8)
            self.draw_reticle_marker(
                position=center,
                direction=direction,
                radius=reticle_radius,
                color=kw.get("stroke_color") or "#fff",
            )

        if label:
            label_position = bb.top_left
            self.draw_label(
                label_position.x,
                label_position.y,
                label,
                color=kw.get("stroke_color"),
                baseline="bottom",
            )

    def draw_arrow_marker(
        self,
        start: Vec2Like,
        end: Vec2Like,
        *,
        label: str | None = None,
        space: CoordinateSpaceOrMatrix = None,
        arm_length: float | EllipsisType = ...,
        color: ColorOrAuto = "auto",
        thickness: float | EllipsisType = ...,
        outline_color: Color | None | EllipsisType = ...,
        outline_thickness: float | EllipsisType = ...,
    ):
        matrix = self.matrix_for_space(space)

        kw = DrawingKw(
            thickness=self.styles.arrow_thickness if thickness is ... else thickness,
            stroke_color=color,
            fill_color=None,
            outline_color=self.styles.arrow_outline_color if outline_color is ... else outline_color,
            outline_thickness=self.styles.arrow_outline_thickness if outline_thickness is ... else outline_thickness,
        )
        kw = self._process_drawing_kw(kw, space=matrix)

        if arm_length is ...:
            arm_length = self.styles.arrow_arm_length

        self.drawing.draw_arrow(
            start,
            end,
            arm_length=arm_length,
            **kw,
        )

        if label:
            start1 = matrix.map_point(start)
            self.draw_label(
                start1.x,
                start1.y,
                label,
                color=kw.get("stroke_color"),
                baseline="middle",
                align="center",
            )

    def draw_reticle_marker(
        self,
        position: Vec2Like,
        direction: Vec2Like | Angle,
        *,
        radius: float | EllipsisType = ...,
        space: CoordinateSpaceOrMatrix = None,
        label: str | None = None,
        feature_size: float | EllipsisType = ...,
        color: ColorOrAuto = "auto",
        thickness: float | EllipsisType = ...,
        outline_color: Color | EllipsisType = ...,
        outline_thickness: float | EllipsisType = ...,
    ):
        matrix = self.matrix_for_space(space)

        kw = DrawingKw(
            fill_color=None,
            stroke_color=color,
            thickness=self.styles.reticle_thickness if thickness is ... else thickness,
            outline_color=self.styles.reticle_outline_color if outline_color is ... else outline_color,
            outline_thickness=self.styles.reticle_outline_thickness if outline_thickness is ... else outline_thickness,
        )
        kw = self._process_drawing_kw(kw, space=matrix)

        radius = radius if radius is not ... else self.styles.reticle_radius
        feature_size = feature_size if feature_size is not ... else self.styles.reticle_feature_size

        self.drawing.draw_reticle(
            *map(float, position),
            radius=radius,
            direction=direction,
            feature_size=feature_size,
            **kw,
        )

        if label:
            x1, y1, r1 = Circle(*position, radius=radius).transform(matrix)

            lx = x1
            ly = y1 + r1 + kw.get("outline_thickness", 0) * 3
            self.draw_label(
                lx,
                ly,
                label,
                color=kw.get("stroke_color"),
                baseline="top",
                align="center",
            )

    def draw_rotation_marker(
        self,
        position: Vec2Like,
        start: Angle,
        delta: Angle,
        *,
        radius: float | EllipsisType = ...,
        space: CoordinateSpaceOrMatrix = None,
        label: str | None = None,
        color: ColorOrAuto = "auto",
        thickness: float | EllipsisType = ...,
        outline_color: Color | EllipsisType = ...,
        outline_thickness: float | EllipsisType = ...,
        draw_extension_lines: bool | Literal["start", "end", "both"] = True,
        inner_radius: float | None = None,
    ):
        position = Vec2(position)
        radius = radius if radius is not ... else self.styles.reticle_radius
        inner_radius = inner_radius or 0
        matrix = self.matrix_for_space(space)

        kw = DrawingKw(
            fill_color=None,
            stroke_color=color,
            thickness=self.styles.arrow_thickness if thickness is ... else thickness,
            outline_color=self.styles.arrow_outline_color if outline_color is ... else outline_color,
            outline_thickness=self.styles.arrow_outline_thickness if outline_thickness is ... else outline_thickness,
        )
        kw = self._process_drawing_kw(kw, space=matrix)

        arm_length = self.styles.arrow_arm_length

        end = start + delta
        nearly_end = end - Angle(degrees=math.copysign(0.01, delta.radians))
        mid = start + (delta * 0.5)

        start_dir = start.direction()
        end_dir = end.direction()
        mid_dir = mid.direction()

        arc_start = position + start_dir.scale(radius)
        arc_mid = position + mid_dir.scale(radius)
        arc_end = position + end_dir.scale(radius)
        arc_nearly_end = position + nearly_end.direction().scale(radius)
        ext_start = position + start_dir.scale(inner_radius)
        ext_end = position + end_dir.scale(inner_radius)

        if draw_extension_lines is not False:
            ext_kw = kw | DrawingKw(outline_color=None)
            with self.drawing.draw_context(ext_kw) as (ctx, opts):
                if draw_extension_lines in ("start", "both", True):
                    ctx.move_to(*ext_start)
                    ctx.line_to(*arc_start)
                if draw_extension_lines in ("end", "both", True):
                    ctx.move_to(*arc_end)
                    ctx.line_to(*ext_end)

        with self.drawing.draw_context(kw) as (ctx, opts):
            ctx.arc(
                *position,
                radius=radius,
                start=start.radians,
                end=end.radians,
                counterclockwise=delta.radians < 0,
            )
            self.drawing.path_arrow(arc_nearly_end, arc_end, arm_length=arm_length, transform_inv=opts.transform_inv)

        if label:
            offset = arm_length * 2
            arc_mid = position + mid_dir.scale(radius + matrix.inverse().map_radius(offset))
            label_anchor = matrix.map_point(arc_mid)
            self.draw_label(
                *label_anchor,
                text=label,
                color=kw.get("stroke_color"),
                baseline="middle",
                align="left" if label_anchor.x > position.x else "right",
            )
