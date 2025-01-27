# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from glimmer.common.canvas2d import Color
from glimmer.common.canvas2d.default import CanvasRenderingContext2D
from glimmer.common.math import Vec2D
from glimmer.vision import Annotator, VisionImage
from glimmer.vision.spatial_transform import SpatialTransform

from .board_pose import BoardPose
from .placement_info import PlacementInfo


def make_placement_to_image_transform(
    *, img: VisionImage, board_pose: BoardPose, placement: PlacementInfo
) -> SpatialTransform:
    """Given a board pose, placement info, and image with camera pose information, returns a spatial transform for
    transforming between image space and local placement space."""
    b2i = board_pose.board_to_image_transform(img).forward
    b2l = placement.local().forward
    l2i = b2i @ b2l
    return SpatialTransform.create(forward=l2i)


def annotate_placement(
    img: VisionImage,
    board_pose: BoardPose,
    placement: PlacementInfo,
    color: Color | None = None,
):
    """Higher-level helper for annotating placements on an image taken from the top camera."""
    ann = Annotator(img)
    ann.darken(0.5)

    transform = make_placement_to_image_transform(img=img, board_pose=board_pose, placement=placement)

    draw_placement(
        ctx=ann.context,
        placement_to_image=transform,
        crosshair_color=color,
        label=f"{placement.reference}\n{placement.value}\n{placement.position.x}, {placement.position.y}, {placement.rotation}°",
    )

    return ann


def draw_placement(
    *,
    ctx: CanvasRenderingContext2D,
    placement_to_image: SpatialTransform,
    label: str = "",
    marker_size: float = 0.2,
    thickness: float = 3,
    outline_color: Color = "#000",
    crosshair_color: Color | None = "#f0f",
    crosshair_size: float = 2,
    arrow_color: Color = "#ff0",
    arrow_size: float = 0.2,
    label_font: str = "16px sans",
    label_color: Color = "#fff",
):
    """Lower-level helper to draw a placement on an image."""
    if crosshair_color is None:
        crosshair_color = "#f0f"

    # Placement local -> Image space
    p2i = placement_to_image.forward
    local_center = p2i @ Vec2D(0, 0)

    outline_thickness = thickness + 4
    marker_radius = (local_center - p2i @ Vec2D(marker_size, 0)).magnitude()

    # Orientation arrow
    ctx.begin_path()
    ctx.move_to(*local_center)
    ctx.line_to(*(p2i @ Vec2D(crosshair_size, 0)))
    ctx.move_to(*(p2i @ Vec2D(crosshair_size - arrow_size, -arrow_size)))
    ctx.line_to(*(p2i @ Vec2D(crosshair_size, 0)))
    ctx.line_to(*(p2i @ Vec2D(crosshair_size - arrow_size, +arrow_size)))
    ctx.line_width = outline_thickness
    ctx.stroke_style = outline_color
    ctx.stroke()
    ctx.line_width = thickness
    ctx.stroke_style = arrow_color
    ctx.stroke()

    # Crosshairs & marker
    ctx.begin_path()
    ctx.move_to(*(p2i @ Vec2D(-crosshair_size, 0)))
    ctx.line_to(*local_center)
    ctx.move_to(*(p2i @ Vec2D(0, -crosshair_size)))
    ctx.line_to(*(p2i @ Vec2D(0, crosshair_size)))
    ctx.circle(*local_center, radius=marker_radius)
    ctx.line_width = outline_thickness
    ctx.stroke_style = outline_color
    ctx.stroke()
    ctx.line_width = thickness
    ctx.stroke_style = crosshair_color
    ctx.stroke()

    # Label
    label_px = local_center + Vec2D(marker_radius, marker_radius)
    ctx.font = label_font
    ctx.stroke_style = outline_color
    ctx.stroke_text(label, *label_px)
    ctx.fill_style = label_color
    ctx.fill_text(label, *label_px)
