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
from glimmer.common.geometry import Angle, BBox2, CameraPose, Matrix3, Vec2, Vec2Like
from glimmer.simulator.state import BoardState, NozzleState, PartState, SimulatorState
from glimmer.vision import Drawing

from .helpers import draw_image_upright, is_visible_in_profile

_M3_BOLT_HEAD_IMG = SkiaSVGImage.load(resources.resources_path("m3-bolt-head.svg", "glimmer.simulator"))


type ValueOrFn[T, S = Node] = Callable[[S], T] | T


@dataclass(kw_only=True)
class Node:
    state: SimulatorState = field(default_factory=SimulatorState)

    def is_debug_enabled(self) -> bool:
        return self.state.visualizer.show_debug_markers

    def reify[T, S](self: S, fn_or_value: ValueOrFn[T, S]) -> T:
        match fn_or_value:
            case Callable():
                return fn_or_value(self)
            case _:
                return fn_or_value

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
        state = self.state
        workspace_color = state.visualizer.workspace_color
        grid_color = state.visualizer.grid_color
        workplane_z = state.workplane_z
        bbox3 = state.limits_bbox()
        bbxy = bbox3.xy
        bbxz = bbox3.xz

        match view:
            case "top" | "overview":
                drawing.draw_rect(bbxy, fill_color=workspace_color, stroke_color=grid_color, thickness=0.5)
                drawing.draw_grid(bbxy.start, spacing=50, extents=bbxy, stroke_color=grid_color, thickness=0.5)

            case "profile":
                drawing.draw_rect(bbxz, fill_color=workspace_color, stroke_color=grid_color, thickness=0.5)
                drawing.draw_grid(bbxz.start, spacing=5, extents=bbxz, stroke_color=grid_color, thickness=0.5)
                drawing.draw_polyline(
                    [(bbxz.start.x, workplane_z), (bbxz.end.x, workplane_z)], stroke_color="#f00", thickness=0.5
                )

            case _:
                pass


@dataclass(kw_only=True)
class WorkspaceBoardsNode(Node):
    """Displays all boards within `state.boards`."""

    def _board_nodes(self):
        for board_state in self.state.boards:
            yield BoardNode(state=self.state, board_state=board_state)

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
            yield PartNode(state=self.state, part_state=part_state)

    @override
    def draw(self, *, drawing: Drawing, view: str, **kwargs):
        for node in self._part_nodes():
            node.draw(drawing=drawing, view=view)


@dataclass(kw_only=True)
class BoardNode(Node):
    """Displays a single board"""

    board_state: ValueOrFn[BoardState]

    @override
    def draw(self, *, drawing: Drawing, view: str, **kwargs):
        if not (board_state := self.reify(self.board_state)).board:
            return

        board = board_state.board
        obb = board_state.posed_obb()
        img = board.image

        match view:
            case "top" | "overview":
                draw_image_upright(img, drawing.context, dst=obb)

                if self.is_debug_enabled():
                    drawing.draw_rotated_rect(obb, stroke_color="#f0f", thickness=0.5)
                    drawing.draw_circle(*board_state.position, radius=3, stroke_color="#f0f", thickness=1)

            case "profile":
                bb = obb.bbox2d
                if not is_visible_in_profile(self.state, bb):
                    return

                z = self.state.workplane_z
                bb = BBox2((bb.start.x, z), (bb.end.x, z - board.thickness))

                drawing.draw_rect(bb, fill_color="#3f3")

            case _:
                pass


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

    camera_pose: ValueOrFn[CameraPose]
    color: Color = "#0ff"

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

    nozzle_state: ValueOrFn[NozzleState]
    focal_length: float = 50
    color: Color = "#0ff"
    part: PartNode = field(init=False)

    def __post_init__(self):
        self.part = PartNode(state=self.state, part_state=lambda _: self.get_part_state())
        self.children = [self.part]

    def get_part_state(self) -> PartState:
        state = self.reify(self.nozzle_state)
        part = state.part
        pose = state.part_pose()
        z = state.xyz().z
        return PartState(part=part, pose_=pose, z=z)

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

            case "profile":
                x, y, z = state.xyz()

                # Nozzle tip circles
                # TODO: Show runout?
                for c_d, c_z, c_color in self._NOZZLE_CIRCLES:
                    drawing.draw_circle(position.x, z + c_z, radius=c_d / 2, fill_color=c_color)
                    pass

                position = Vec2(position.x, z)
                drawing.draw_circle(*position, radius=1, fill_color="#f00")

                tip_position = Vec2(tip_position.x, z)
                drawing.draw_circle(*tip_position, radius=0.5, fill_color="#ff0")

            case _:
                pass

    def _matrix_for_z(self, z):
        return Matrix3([1, 0, 0, 0, 1, 0, 0, 0, (self.focal_length + z) / self.focal_length])


@dataclass(kw_only=True)
class PartNode(Node):
    """Displays a part using the appropriate image and dimensions for top/bottom views."""

    part_state: ValueOrFn[PartState]

    @override
    def draw(self, *, drawing: Drawing, view: str, **kwargs):
        if not (part_state := self.reify(self.part_state)):
            return
        if not (part := part_state.part):
            return

        z = part_state.xyz().z
        thickness = part.thickness
        pose = part_state.pose()
        center = pose.map_origin()
        direction = pose.map_vector((1, 0))
        bb = part.bbox2()
        obb = part_state.posed_obb()

        match view:
            case "top" | "overview":
                image = part.top_image
                draw_image_upright(image, drawing.context, dst=obb)
                self._draw_debug_markers(drawing, pose, center, direction, bb)

            case "bottom":
                image = part.bottom_image
                draw_image_upright(image, drawing.context, dst=obb)
                self._draw_debug_markers(drawing, pose, center, direction, bb)

            case "profile":
                bb = obb.bbox2d

                if not is_visible_in_profile(self.state, bb):
                    return

                bb = BBox2((bb.start.x, z), (bb.end.x, z - thickness))
                drawing.draw_rect(bb, fill_color="#ff3")

            case _:
                return

    def _draw_debug_markers(self, drawing, pose, center, direction, bb):
        if not self.is_debug_enabled():
            return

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
        drawing.context.save()
        drawing.context.transform(*pose.to_affine())
        drawing.draw_rect(bb, stroke_color=color, thickness=0.1)
        drawing.context.restore()
