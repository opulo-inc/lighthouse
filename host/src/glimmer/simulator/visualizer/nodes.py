# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import ClassVar, Final, final, override

from glimmer.common import colormaps, resources
from glimmer.common.canvas2d import Color
from glimmer.common.canvas2d.skia import SkiaSVGImage
from glimmer.common.geometry import Angle, BBox2, CameraPose, Matrix3, Vec2, Vec2Like
from glimmer.simulator.models import Board, Lumen, Nozzle, Part, PartDefinition, StripFeeder
from glimmer.vision import Drawing

from .helpers import draw_image_upright, is_visible_in_profile

_M3_BOLT_HEAD_IMG = SkiaSVGImage.load(resources.resources_path("m3-bolt-head.svg", "glimmer.simulator"))
_FALLBACK_LUMEN: Final = Lumen()

type ValueOrFn[T, S = Node] = Callable[[S], T] | T


@dataclass(kw_only=True)
class Context:
    debug_markers_enabled: bool = False
    debug_color: Color = "#f0f"
    workspace_color: Color = "#111"
    grid_color: Color = "#fff7"


_FALLBACK_CONTEXT: Final = Context()


@dataclass(kw_only=True)
class Node:
    state: Lumen = field(default_factory=lambda: _FALLBACK_LUMEN)
    context: Context = field(default_factory=lambda: _FALLBACK_CONTEXT)

    def reify[T, S](self: S, fn_or_value: ValueOrFn[T, S]) -> T:
        match fn_or_value:
            case Callable():
                return fn_or_value(self)
            case _:
                return fn_or_value

    def update(self, state: Lumen, context: Context):
        self.state = state
        self.context = context

    def draw(self, *, drawing: Drawing, view: str, **kwargs):
        pass


@dataclass(kw_only=True)
class ContainerNode(Node):
    children: list[Node] = field(default_factory=list)

    @final
    @override
    def update(self, state: Lumen, context: Context):
        super().update(state=state, context=context)
        self.update_self(state=state, context=context)
        for child in self.children:
            child.update(state=state, context=context)

    def update_self(self, state: Lumen, context: Context):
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
        workspace_color = self.context.workspace_color
        grid_color = self.context.grid_color
        workplane_z = state.workplane_z
        bbox3 = state.limits()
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
        for board_state in self.state.boards.values():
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
        for part_state in self.state.parts.values():
            yield PartNode(state=self.state, part=part_state)

    @override
    def draw(self, *, drawing: Drawing, view: str, **kwargs):
        for node in self._part_nodes():
            node.draw(drawing=drawing, view=view)


@dataclass(kw_only=True)
class BoardNode(Node):
    """Displays a single board"""

    board_state: ValueOrFn[Board]

    @override
    def draw(self, *, drawing: Drawing, view: str, **kwargs):
        if not (board_state := self.reify(self.board_state)).definition:
            return

        board = board_state.definition
        obb = board_state.posed_obb()
        img = board.image

        match view:
            case "top" | "overview":
                draw_image_upright(img, drawing.context, dst=obb)

                if self.context.debug_markers_enabled:
                    drawing.draw_rotated_rect(obb, stroke_color="#f0f", thickness=0.5)
                    drawing.draw_circle(*board_state.position, radius=1, stroke_color="#f0f", thickness=0.25)

            case "profile":
                bb = obb.bbox2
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
        return self.state.bottom_camera.xy()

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

                if self.context.debug_markers_enabled:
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

    _GANTRY_BODY_COLOR: ClassVar[Color] = "#303C51"
    _NOZZLE_CIRCLES: ClassVar[list[tuple[float, float, Color]]] = [
        # diameter, z, color
        (10.8, 12.5, r"oklch(70% 17% 274deg)"),
        (10.8, 11.4, r"oklch(62% 18% 274deg)"),
        (6.4, 11.4, r"oklch(63% 20% 277deg)"),
        (6.4, 6.2, r"oklch(38% 17% 276deg)"),
        (3.2, 5.8, r"oklch(31% 13% 271deg)"),
        (5.2, 3.7, r"oklch(62% 19% 268deg)"),
        (2.6, 3.7, r"oklch(34% 11% 275deg)"),
        (1.6, 1, r"oklch(47% 15% 276deg)"),
        (1, 1, r"oklch(53% 23% 279deg)"),
        (1, 0, r"oklch(67% 18% 284deg)"),
        (0.44, 0, "#000000"),
    ]

    label: str = ""
    nozzle_state: ValueOrFn[Nozzle]
    focal_length: float = 50
    color: Color = "#0ffa"
    part: PartNode = field(init=False)

    def __post_init__(self):
        self.part = PartNode(
            state=self.state,
            part=lambda _: self.reify(self.nozzle_state).part(),
            show_in_bottom_view=True,
        )
        self.children = [self.part]

    @override
    def draw_self(self, *, drawing: Drawing, view: str, **kwargs):
        state = self.reify(self.nozzle_state)
        colors = iter(colormaps.qualitative_light())
        position = state.xy()
        rotation = state.r()
        tip_position = state.tip_xy()
        runout_circle = state.runout_circle
        runout_center = position + runout_circle[:2]
        runout_phase = state.runout_phase
        runout_phase_start = Angle(degrees=runout_phase).direction().scale(runout_circle[2])
        part = state.part()
        part_center = part.xy() if part else Vec2()
        part_orbit_radius = (part_center - runout_center).magnitude()
        camera_position = self.state.bottom_camera.xy()
        relative_position = state.xy() - camera_position
        ctx = drawing.context

        match view:
            # Just draw a simple reticle for the overview
            case "top" | "overview":
                drawing.draw_reticle(
                    *tip_position,
                    radius=3,
                    direction=rotation,
                    stroke_color=self.color,
                    thickness=0.25,
                    outline_color="#000e",
                    outline_thickness=0.01,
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
                ctx.scale(1, -1)  # Flip Y-axis for canvas coordinates
                ctx.begin_path()
                ctx.fill_style = self._GANTRY_BODY_COLOR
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

                # Label
                ctx.font = "0.5px bold sans-serif"
                ctx.fill_style = self.color
                ctx.text_align = "center"
                ctx.text_baseline = "top"
                ctx.fill_text(self.label, 0, -sh / 2 + 1)

                ctx.restore()

                # Nozzle tip circles
                for d, z, c in self._NOZZLE_CIRCLES:
                    m3 = self._matrix_for_z(z)
                    r = m3.map_radius(d / 2)
                    runout = m3.map_vector(state.runout_at_tip())
                    xy = relative_position + runout

                    x_, y_ = m3.map_point(xy)

                    ctx.begin_path()
                    ctx.circle(x_, y_, r)
                    ctx.fill_style = c
                    ctx.fill()

                ctx.restore()

                if self.context.debug_markers_enabled:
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

    part: ValueOrFn[Part | None]
    show_in_bottom_view: bool = False

    @override
    def draw(self, *, drawing: Drawing, view: str, **kwargs):
        if view == "bottom" and not self.show_in_bottom_view:
            return

        if not (part := self.reify(self.part)):
            return

        definition = part.definition

        pose = part.pose()
        center = pose.map_origin()
        direction = pose.map_vector((1, 0))
        bb = definition.bbox2()
        obb = part.posed_obb()

        match view:
            case "top" | "overview":
                image = definition.top_image
                draw_image_upright(image, drawing.context, dst=obb)
                self._draw_debug_markers(drawing, pose, center, direction, bb)

            case "bottom":
                image = definition.bottom_image
                draw_image_upright(image, drawing.context, dst=obb)
                self._draw_debug_markers(drawing, pose, center, direction, bb)

            case "profile":
                posed_bb3 = part.posed_bb3()
                if not is_visible_in_profile(self.state, posed_bb3.xy):
                    return

                drawing.draw_rect(posed_bb3.xz, fill_color="#ff3")

            case _:
                return

    def _draw_debug_markers(self, drawing, pose, center, direction, bb):
        if not self.context.debug_markers_enabled:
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


@dataclass(kw_only=True)
class WorkspaceStripFeedersNode(Node):
    def _strip_feeder_nodes(self):
        for feeder in self.state.strip_feeders.feeders:
            yield StripFeederNode(state=self.state, feeder=feeder)

    @override
    def draw(self, *, drawing: Drawing, view: str, **kwargs):
        for node in self._strip_feeder_nodes():
            node.draw(drawing=drawing, view=view)


@dataclass(kw_only=True)
class StripFeederNode(Node):
    feeder: ValueOrFn[StripFeeder | None]

    @override
    def draw(self, *, drawing: Drawing, view: str, **kwargs):
        if view == "bottom":
            return

        if not (feeder := self.reify(self.feeder)):
            return

        color = colormaps.nth(colormaps.qualitative_light(), 10)
        color2 = colormaps.nth(colormaps.qualitative_light(), 11)
        color3 = colormaps.nth(colormaps.qualitative_light(), 12)

        drawing.draw_reticle(
            *feeder.xyz.xy,
            radius=2,
            direction=feeder.rotation,
            feature_size=0.3,
            stroke_color=color,
            thickness=0.1,
        )

        if (part := feeder.part) is None:
            return

        definition = PartDefinition.create(part)

        part_size = Vec2(definition.width, definition.height)
        part_size_padded = part_size + Vec2(2, 2)

        parts_bbox = BBox2.create_center_and_size(
            feeder.nth_offset(0),
            part_size_padded,
        ) + BBox2.create_center_and_size(
            feeder.nth_offset(feeder.total - 1),
            part_size_padded,
        )

        drawing.context.save()
        drawing.context.translate(*feeder.xyz.xy)
        drawing.context.rotate(Angle(degrees=feeder.rotation).radians)

        drawing.draw_rect(parts_bbox, fill_color="#ccc", stroke_color=color, thickness=0.1)

        for n in range(feeder.total):
            drawing.draw_rect(
                BBox2.create_center_and_size(
                    feeder.nth_offset(n),
                    part_size_padded,
                ),
                fill_color="#aaa",
            )

        drawing.draw_arrow(
            (0, 0),
            feeder.minor_step,
            1,
            thickness=0.1,
            stroke_color=color2,
        )

        if feeder.mode == "tray":
            drawing.draw_arrow(
                (0, 0),
                feeder.major_step,
                1,
                thickness=0.1,
                stroke_color=color3,
            )

        drawing.context.restore()
