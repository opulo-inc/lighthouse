# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import ClassVar, final, override

from glimmer.common import colormaps, resources
from glimmer.common.canvas2d import Color
from glimmer.common.canvas2d.skia import SkiaSVGImage
from glimmer.common.geometry import Angle, BBox2, CameraPose, Matrix3, Vec2Like
from glimmer.simulator.state import BoardState, NozzleState, PartState, SimulatorState
from glimmer.vision import Drawing

from .helpers import draw_image_upright

_M3_BOLT_HEAD_IMG = SkiaSVGImage.load(resources.resources_path("m3-bolt-head.svg", "glimmer.simulator"))


type StateFnOrValue[T] = Callable[[SimulatorState], T] | T


def reify_state[T](fn_or_value: StateFnOrValue[T], state: SimulatorState) -> T:
    match fn_or_value:
        case Callable():
            return fn_or_value(state)
        case _:
            return fn_or_value


@dataclass(kw_only=True)
class Node:
    state: SimulatorState = field(init=False, default_factory=SimulatorState)

    def is_debug_enabled(self) -> bool:
        return self.state.visualizer.show_debug_markers

    def reify[T](self, state_fn: StateFnOrValue[T]) -> T:
        return reify_state(state_fn, self.state)

    def update(self, state: SimulatorState):
        self.state = state

    def draw(self, *, drawing: Drawing, view: str, **kwargs):
        pass


@dataclass(kw_only=True)
class ContainerNode(Node):
    children: list[Node] = field(default_factory=list)

    @final
    @override
    def update(self, state: SimulatorState):
        self.state = state
        self.update_self(state)
        for child in self.children:
            child.update(state)

    def update_self(self, state: SimulatorState):
        pass

    @final
    @override
    def draw(self, *, drawing: Drawing, view: str, **kwargs):
        self.draw_self(drawing=drawing, view=view)
        for child in self.children:
            child.draw(drawing=drawing, view=view)

    def draw_self(self, *, drawing: Drawing, view: str, **kwargs):
        pass


@dataclass(kw_only=True)
class WorkspaceNode(Node):
    """Shows the workspace of the machine as a grid."""

    @override
    def draw(self, *, drawing: Drawing, view: str, **kwargs):
        if view not in ("top", "overview"):
            return

        state = self.state
        bbox = state.limits_bbox().xy
        workspace_color = state.visualizer.workspace_color
        grid_color = state.visualizer.grid_color
        drawing.draw_rect(bbox, fill_color=workspace_color, stroke_color=grid_color, thickness=0.5)
        drawing.draw_grid(bbox.start, spacing=50, extents=bbox, stroke_color=grid_color, thickness=0.5)


@dataclass(kw_only=True)
class WorkspaceBoardsNode(Node):
    """Displays all boards within `state.boards`."""

    def _board_nodes(self):
        for board_state in self.state.boards:
            yield BoardNode(board_state=board_state)

    @override
    def draw(self, *, drawing: Drawing, view: str, **kwargs):
        for node in self._board_nodes():
            node.draw(drawing=drawing, view=view)


@dataclass(kw_only=True)
class WorkspacePartsNode(Node):
    """Displays all parts within `state.parts`.

    Parts attached to nozzles are handled by `NozzleNode`.
    """

    def _part_nodes(self):
        for part_state in self.state.parts:
            yield PartNode(part_state=part_state)

    @override
    def draw(self, *, drawing: Drawing, view: str, **kwargs):
        for node in self._part_nodes():
            node.draw(drawing=drawing, view=view)


@dataclass(kw_only=True)
class BoardNode(Node):
    """Displays a single board"""

    board_state: StateFnOrValue[BoardState]

    @override
    def draw(self, *, drawing: Drawing, view: str, **kwargs):
        if view not in ("top", "overview"):
            return

        if not (board_state := self.reify(self.board_state)).board:
            return

        img = board_state.board.image
        bb = board_state.posed_obb()
        draw_image_upright(img, drawing.context, dst=bb)

        if self.is_debug_enabled():
            bb = board_state.posed_obb()
            drawing.draw_rotated_rect(bb, stroke_color="#f0f", thickness=0.5)
            drawing.draw_circle(*board_state.position, radius=3, stroke_color="#f0f", thickness=1)


@dataclass(kw_only=True)
class NozzleMarkNode(Node):
    """Displays a simple nozzle mark, like the one used by `nozzle_mark_offset_calibration`."""

    @override
    def draw(self, *, drawing: Drawing, view: str, **kwargs):
        if view not in ("top", "overview"):
            return

        if not (circle := self.state.nozzle_mark_circle):
            return

        drawing.draw_rect(BBox2.create_center_and_size(circle[:2], (10, 10)), fill_color="#f2ff5e")
        drawing.draw_circle(*circle, fill_color="#333")


@dataclass(kw_only=True)
class BottomCameraNode(Node):
    """Draws the bottom camera. For the top/overview it draws a representation of the bottom camera's appearance. For
    the bottom view it draws a background grid."""

    def position(self) -> Vec2Like:
        return self.state.bottom_camera.position()

    @override
    def draw(self, *, drawing: Drawing, view: str, **kwargs):
        pos = self.position()

        match view:
            case "top" | "overview":
                drawing.draw_circle(*pos, radius=22, fill_color="#fff")
                drawing.draw_circle(*pos, radius=10, fill_color="#000")
                drawing.draw_circle(*pos, radius=6, fill_color="#333")
                drawing.draw_circle(*pos, radius=4, fill_color="#666")
            case "bottom":
                drawing.draw_grid(pos, spacing=5, stroke_color="#fff2", thickness=0.1)

                if self.is_debug_enabled():
                    drawing.draw_crosshairs(
                        *pos,
                        radius=100,
                        stroke_color=colormaps.nth(colormaps.qualitative_light(), 0),
                        thickness=0.02,
                    )
            case _:
                pass


@dataclass(kw_only=True)
class CameraFrameNode(Node):
    """Draws a box representing the camera's viewport in the overview."""

    camera_pose: StateFnOrValue[CameraPose]
    color: Color = "#0f0"

    @override
    def draw(self, *, drawing: Drawing, view: str, **kwargs):
        if view != "overview":
            return

        camera = self.reify(self.camera_pose)
        color = self.color

        bb = BBox2(*camera.world_camera.reverse.map_points(((0, 0), camera.image_size)))
        thickness = 1
        drawing.draw_rect(bb, stroke_color=color, thickness=thickness)
        drawing.draw_crosshairs(*bb.center, radius=min(bb.size) * 0.25, stroke_color=color, thickness=thickness)


@dataclass(kw_only=True)
class NozzleNode(ContainerNode):
    """Draws the nozzle and handles any attached parts."""

    _NOZZLE_CIRCLES: ClassVar[list[tuple[float, float, str]]] = [
        # diameter, z, color
        (10.8, 12.5, "#AFBBEB"),
        (10.8, 11.4, "#95A1D1"),
        (6.4, 11.4, "#9BA4DC"),
        (6.4, 6.2, "#545B84"),
        (3.2, 5.8, "#404968"),
        (5.2, 3.7, "#8FA2D4"),
        (2.6, 3.7, "#4B516C"),
        (1.6, 1, "#6E759B"),
        (1, 1, "#7E84C0"),
        (1, 0, "#AFB0E2"),
        (0.44, 0, "#000000"),
    ]

    nozzle_state: StateFnOrValue[NozzleState]
    focal_length: float = 50
    color: Color = "#0ff"
    part: PartNode = field(init=False)

    def __post_init__(self):
        self.part = PartNode(part_state=lambda _: self.get_part_state())
        self.children = [self.part]

    def get_part_state(self) -> PartState:
        state = self.reify(self.nozzle_state)
        part = state.part
        pose = state.part_pose()
        return PartState(part=part, pose_=pose)

    @override
    def draw_self(self, *, drawing: Drawing, view: str, **kwargs):
        state = self.reify(self.nozzle_state)
        colors = iter(colormaps.qualitative_light())
        position = state.position()
        rotation = state.rotation()
        tip_position = state.tip_position()
        runout_circle = state.runout_circle
        runout_center = position + runout_circle[:2]
        runout_phase = state.runout_phase
        runout_phase_start = Angle(degrees=runout_phase).direction().scale(runout_circle[2])
        part_state = self.get_part_state()
        part_center = part_state.pose().map_origin()
        part_orbit_radius = (part_center - runout_center).magnitude()
        camera_position = self.state.bottom_camera.position()
        relative_position = state.position() - camera_position
        ctx = drawing.context

        match view:
            # Just draw a simple reticle for the overview
            case "top" | "overview":
                drawing.draw_reticle(
                    *state.tip_position(),
                    radius=10,
                    direction=state.rotation(),
                    stroke_color=self.color,
                    thickness=1,
                )

            case "bottom":
                ctx.save()
                ctx.translate(*camera_position)

                # Z-gantry body
                mz23 = self._matrix_for_z(23)
                x, y = mz23.map_point(*relative_position)
                sw, sh = mz23.map_vector((38, 33))

                ctx.save()
                ctx.translate(x, y)
                ctx.begin_path()
                ctx.fill_style = "#2D3F50"
                ctx.fill_rect(-sw / 2, -sh / 2, sw, sh)

                # Body bolt heads
                sw2, sh2 = mz23.map_vector((23 / 2, 23 / 2))
                bw, bh = mz23.map_vector((_M3_BOLT_HEAD_IMG.intrinsic_width, _M3_BOLT_HEAD_IMG.intrinsic_height))
                bw2, bh2 = bw / 2, bh / 2
                bolt_positions = [
                    (-sw2 - bw2, -sh2 - bh2),
                    (-sw2 - bw2, sh2 - bh2),
                    (sw2 - bw2, sh2 - bh2),
                    (sw2 - bw2, -sh2 - bh2),
                ]
                for x, y in bolt_positions:
                    ctx.draw_image(_M3_BOLT_HEAD_IMG, dx=x, dy=y, dwidth=bw, dheight=bh)

                ctx.restore()

                # Nozzle tip circles
                for d, z, c in self._NOZZLE_CIRCLES:
                    m3 = self._matrix_for_z(z)
                    r = m3.map_radius(d / 2)
                    runout = m3.map_vector(state.runout())
                    xy = relative_position + runout

                    x_, y_ = m3.map_point(xy)

                    ctx.begin_path()
                    ctx.circle(x_, y_, r)
                    ctx.fill_style = c
                    ctx.fill()

                ctx.restore()

                if self.is_debug_enabled():
                    # Nozzle position
                    c = next(colors)
                    drawing.draw_crosshairs(*position, radius=0.2, stroke_color=c, thickness=0.1)

                    # Runout orbit
                    c = next(colors)
                    drawing.draw_circle(*runout_center, radius=0.05, stroke_color=c, thickness=0.1)
                    drawing.draw_circle(*runout_center, radius=runout_circle[2], stroke_color=c, thickness=0.1)
                    drawing.draw_circle(*runout_center + runout_phase_start, radius=0.2, stroke_color=c, thickness=0.1)

                    # Part orbit
                    drawing.draw_circle(
                        *runout_center, radius=part_orbit_radius, stroke_color=next(colors), thickness=0.1
                    )

                    # Tip position
                    drawing.draw_reticle(
                        *tip_position,
                        radius=1,
                        direction=rotation,
                        stroke_color=next(colors),
                        thickness=0.1,
                        feature_size=0.2,
                    )

            case _:
                pass

    def _matrix_for_z(self, z):
        return Matrix3([1, 0, 0, 0, 1, 0, 0, 0, (self.focal_length + z) / self.focal_length])


@dataclass(kw_only=True)
class PartNode(Node):
    """Displays a part using the appropriate image and dimensions for top/bottom views."""

    part_state: StateFnOrValue[PartState]

    @override
    def draw(self, *, drawing: Drawing, view: str, **kwargs):
        if not (part_state := self.reify(self.part_state)):
            return
        if not (part := part_state.part):
            return

        pose = part_state.pose()
        center = pose.map_origin()
        direction = pose.map_vector((1, 0))
        bb = part_state.posed_obb()

        match view:
            case "top" | "overview":
                image = part.top_image
            case "bottom":
                image = part.bottom_image
            case _:
                return

        draw_image_upright(image, drawing.context, dst=bb)

        if self.is_debug_enabled():
            color = colormaps.nth(colormaps.qualitative_light(), 10)

            # Reticle showing part center and orientation
            drawing.draw_reticle(
                *center,
                radius=1.2,
                direction=direction,
                feature_size=0.3,
                stroke_color=color,
                thickness=0.1,
            )

            # outline showing part size
            bb = part.bbox2()
            drawing.context.save()
            drawing.context.transform(*pose.to_affine())
            drawing.draw_rect(bb, stroke_color=color, thickness=0.1)
            drawing.context.restore()
