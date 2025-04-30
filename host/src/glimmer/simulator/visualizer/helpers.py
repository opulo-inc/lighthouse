# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common.canvas2d import Canvas, CanvasRenderingContext2D, IImageBitmap
from glimmer.common.canvas2d.skia import SkiaSVGImage
from glimmer.common.geometry import BBox2, CameraPose, Matrix3, OBBox2
from glimmer.simulator.state import SimulatorState
from glimmer.vision import Drawing


def draw_image_upright(img: IImageBitmap | SkiaSVGImage, ctx: CanvasRenderingContext2D, dst: OBBox2):
    """A helper for drawing images the right-way up even when the Y-axis is inverted."""
    m3 = Matrix3.create_from_affine(*ctx.get_transform())

    dst_ = dst.transform(m3)
    w, h = dst_.size
    w2, h2 = w / 2, h / 2

    ctx.save()
    ctx.reset_transform()
    ctx.translate(*dst_.center)
    ctx.rotate(dst_.rotation.radians)
    ctx.draw_image(img, dx=-w2, dy=-h2, dwidth=w, dheight=h)
    ctx.restore()


def create_drawing_from_camera(camera_pose: CameraPose) -> Drawing:
    return Drawing(create_canvas_from_camera(camera_pose))


def create_canvas_from_camera(camera_pose: CameraPose) -> CanvasRenderingContext2D:
    w, h = camera_pose.image_size
    matrix = camera_pose.world_camera.forward
    canvas = Canvas(w, h)
    ctx = canvas.get_context()
    ctx.fill_rect(0, 0, w, h)
    ctx.set_transform(*matrix.to_affine())
    return ctx


def is_visible_in_profile(state: SimulatorState, bb: BBox2) -> bool:
    """Returns True if the given bbox should show up in profile view. The profile view is a slice of the xz plane at
    the nozzle's y position. This checks if any nozzle's y position is within the bbox.
    """
    nozzle_positions = (state.left_nozzle.position(), state.right_nozzle.position())
    return any(bb.start.y <= p.y <= bb.end.y for p in nozzle_positions)
