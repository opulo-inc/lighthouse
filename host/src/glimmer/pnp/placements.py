# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# TODO: This is all very hacky! This was thrown together to get to the first pick and place, and should be revisited!


from collections.abc import Iterable
from pathlib import Path

from glimmer.common import canvas2d, colormaps, resources
from glimmer.common.canvas2d import CanvasRenderingContext2D, Color
from glimmer.common.canvas2d.types import PathLike
from glimmer.common.math import Vec2D
from glimmer.common.math.bbox2d import BBox2D
from glimmer.common.math.matrix3 import Matrix3
from glimmer.pnp.pnp import PickAndPlace
from glimmer.vision import Annotator, VisionImage
from glimmer.vision.camera_pose import CameraPose
from glimmer.vision.spatial_transform import SpatialTransform

from .board_pose import BoardPose
from .placement_info import PlacementInfo, load_placement_file


def make_placement_to_image_transform(
    *,
    img_or_camera_pose: VisionImage | CameraPose,
    board_pose: BoardPose,
    placement: PlacementInfo,
) -> SpatialTransform:
    """Given a board pose, placement info, and image with camera pose information, returns a spatial transform for
    transforming between image space and local placement space."""
    b2i = board_pose.board_to_image_transform(img_or_camera_pose).forward
    b2l = placement.local().forward
    l2i = b2i @ b2l
    return SpatialTransform.create(forward=l2i)


def annotate_placement(
    *,
    img: VisionImage,
    board_pose: BoardPose,
    placement: PlacementInfo,
    annotator: Annotator | None = None,
    color: Color | None = None,
):
    """Higher-level helper for annotating placements on an image taken from the top camera."""
    if annotator is None:
        annotator = Annotator(img)
        annotator.darken(0.2)

    transform = make_placement_to_image_transform(img_or_camera_pose=img, board_pose=board_pose, placement=placement)

    draw_placement(
        ctx=annotator.context,
        placement_to_image=transform,
        crosshair_color=color,
        label=f"{placement.reference}\n{placement.value}\n{placement.position.x}, {placement.position.y}, {placement.rotation}°",
    )

    return annotator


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


def snapshot_placement(
    *,
    placement: PlacementInfo,
    pnp: PickAndPlace,
    board_pose: BoardPose,
    create_annotations: bool = True,
    save_as: PathLike | None = None,
    color: Color | None = None,
) -> VisionImage:
    """Takes a snapshot of the given placement using the pick and place top camera."""
    placement_world_position = board_pose.board_to_world(placement.position)
    pnp.move_xy(*placement_world_position)

    img = pnp.take_snapshot("top")

    if create_annotations:
        ann = Annotator(img)
        ann.annotate(img.camera_pose)
        ann.darken(0.1)
        annotate_placement(
            annotator=ann,
            img=img,
            board_pose=board_pose,
            placement=placement,
            color=color,
        )
        img.add_annotation(ann, "placement")

    if save_as:
        img.save(save_as)
        if create_annotations:
            img.save_annotations(save_as)

    return img


def snapshot_placements(
    *,
    placements: Iterable[PlacementInfo],
    pnp: PickAndPlace,
    board_pose: BoardPose,
    create_annotations=True,
    save_as: PathLike | None = None,
) -> dict[str, tuple[PlacementInfo, VisionImage]]:
    """Takes snapshots of each given placement using the pick and place top camera."""
    results = {}

    if save_as is not None:
        save_as = Path(save_as)

    for n, placement in enumerate(placements):
        ss = snapshot_placement(
            placement=placement,
            pnp=pnp,
            board_pose=board_pose,
            create_annotations=create_annotations,
            save_as=save_as.with_stem(f"{save_as.stem}-{placement.reference}") if save_as is not None else None,
            color=colormaps.nth(colormaps.qualitative_light(), n),
        )
        results[placement.reference] = (placement, ss)

    return results


def _main():
    placements = load_placement_file(resources.datasets_path("placement-data/ftp-top.pos"))

    cvs = canvas2d.Canvas(2000, 2000)
    ctx = cvs.get_context()

    bb = BBox2D.from_points(*[p.position for p in placements.values()])
    camera_pose = CameraPose.create_from_known_properties(
        position=bb.center, pixels_per_mm=cvs.width / bb.w * 0.5, image_size=(cvs.width, cvs.height)
    )

    m3 = camera_pose.world_camera.forward
    ctx.set_transform(*m3.to_affine())

    for placement in placements.values():
        tfm = SpatialTransform.create(
            forward=Matrix3.make_translation(*placement.position) @ Matrix3.make_rotation_deg(placement.rotation),
        )
        draw_placement(
            ctx=ctx,
            placement_to_image=tfm,
            label=placement.reference,
            thickness=0.1,
            outline_color="#0000",
            label_font="0.5px sans",
        )

    cvs.save("canvas.webp")


if __name__ == "__main__":
    _main()
