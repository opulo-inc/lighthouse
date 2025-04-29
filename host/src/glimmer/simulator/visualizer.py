# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import ClassVar, final, override

from glimmer.common import colormaps, resources
from glimmer.common.canvas2d import Canvas, CanvasRenderingContext2D, Color, IImageBitmap
from glimmer.common.canvas2d.skia import SkiaSVGImage
from glimmer.common.geometry import Angle, BBox2, CameraPose, ImageSize, Matrix3, OBBox2, Vec2, Vec2Like
from glimmer.vision import Drawing, VisionImage

from .state import Board, BoardState, NozzleState, Part, PartState, SimulatorState

_M3_BOLT_HEAD_IMG = SkiaSVGImage.load(resources.resources_path("m3-bolt-head.svg"))


class Visualizer:
    def __init__(self):
        super().__init__()
        self._scene = _SimulatorScene()

    def _create_canvas(self, pose: CameraPose):
        w, h = pose.image_size
        matrix = pose.world_camera.forward
        canvas = Canvas(w, h)
        ctx = canvas.get_context()
        ctx.fill_rect(0, 0, w, h)
        ctx.set_transform(*matrix.to_affine())
        return Drawing(ctx)

    def _create_camera_pose_from_bb(self, bb: BBox2, render_size: ImageSize) -> CameraPose:
        ppmm = max(render_size) / max(bb.size)
        return CameraPose.create_from_known_properties(
            position=bb.center,
            image_size=render_size,
            pixels_per_mm=ppmm,
            flip_y=True,
        )

    def render_overview(self, state: SimulatorState):
        overview_camera = self._create_camera_pose_from_bb(
            state.limits_bbox().xy,
            state.visualizer.overview_render_size,
        )

        drawing = self._create_canvas(overview_camera)

        self._scene.update(state)
        self._scene.draw_overview(drawing)

        if state.visualizer.show_debug_markers:
            self._scene.draw_overview_debug(drawing)

        return drawing.context.canvas

    def render_top_camera(self, state: SimulatorState):
        pose = state.top_camera.pose()
        drawing = self._create_canvas(pose)

        self._scene.update(state)
        self._scene.draw_top(drawing)

        if state.visualizer.show_debug_markers:
            self._scene.draw_top_debug(drawing)

        return drawing.context.canvas

    def render_bottom_camera(self, state: SimulatorState):
        pose = state.bottom_camera.pose()
        drawing = self._create_canvas(pose)

        self._scene.update(state)
        self._scene.draw_bottom(drawing)

        if state.visualizer.show_debug_markers:
            self._scene.draw_bottom_debug(drawing)

        return drawing.context.canvas

    def capture_top_image(self, state: SimulatorState):
        return VisionImage(self.render_top_camera(state), camera_pose=state.top_camera.pose())

    def capture_bottom_image(self, state: SimulatorState):
        return VisionImage(self.render_bottom_camera(state), camera_pose=state.bottom_camera.pose())

    def capture_board_view(
        self,
        state: SimulatorState,
        board: BoardState | int = 0,
        render_size: ImageSize = (1024, 1024),
        padding: float = 5,
    ):
        if isinstance(board, int):
            board = state.boards[board]

        obb = board.posed_obb()
        bb = obb.bbox2d.grow(padding, padding)
        board_camera = self._create_camera_pose_from_bb(bb, render_size=render_size)
        drawing = self._create_canvas(board_camera)

        self._scene.update(state)
        self._scene.draw_top(drawing)

        return VisionImage(drawing.context.canvas, camera_pose=board_camera)


@dataclass(kw_only=True)
class _Node:
    state: SimulatorState = field(init=False, default_factory=SimulatorState)

    def update(self, state: SimulatorState):
        self.state = state

    def draw_bottom(self, drawing: Drawing):
        pass

    def draw_bottom_debug(self, drawing: Drawing):
        pass

    def draw_top(self, drawing: Drawing):
        pass

    def draw_top_debug(self, drawing: Drawing):
        pass

    def draw_overview(self, drawing: Drawing):
        return self.draw_top(drawing)

    def draw_overview_debug(self, drawing: Drawing):
        return self.draw_top_debug(drawing)


type StateFnOrValue[T] = Callable[[SimulatorState], T] | T


def _reify[T](fn_or_value: StateFnOrValue[T], state: SimulatorState) -> T:
    match fn_or_value:
        case Callable():
            return fn_or_value(state)
        case _:
            return fn_or_value


def _draw_image_helper(img: IImageBitmap | SkiaSVGImage, ctx: CanvasRenderingContext2D, dst: OBBox2):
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


@dataclass(kw_only=True)
class _ContainerNode(_Node):
    children: list[_Node] = field(default_factory=list)

    @final
    @override
    def update(self, state: SimulatorState):
        self.state = state
        for child in self.children:
            child.update(state)

    def draw_bottom_self(self, drawing: Drawing):
        pass

    def draw_bottom_debug_self(self, drawing: Drawing):
        pass

    def draw_top_self(self, drawing: Drawing):
        pass

    def draw_top_debug_self(self, drawing: Drawing):
        pass

    def draw_overview_self(self, drawing: Drawing):
        return self.draw_top_self(drawing)

    def draw_overview_debug_self(self, drawing: Drawing):
        return self.draw_top_debug_self(drawing)

    @final
    @override
    def draw_bottom(self, drawing: Drawing):
        self.draw_bottom_self(drawing)
        for child in self.children:
            child.draw_bottom(drawing)

    @final
    @override
    def draw_bottom_debug(self, drawing: Drawing):
        self.draw_bottom_debug_self(drawing)
        for child in self.children:
            child.draw_bottom_debug(drawing)

    @final
    @override
    def draw_top(self, drawing: Drawing):
        self.draw_top_self(drawing)
        for child in self.children:
            child.draw_top(drawing)

    @final
    @override
    def draw_top_debug(self, drawing: Drawing):
        self.draw_top_debug_self(drawing)
        for child in self.children:
            child.draw_top_debug(drawing)

    @final
    @override
    def draw_overview(self, drawing: Drawing):
        self.draw_overview_self(drawing)
        for child in self.children:
            child.draw_overview(drawing)

    @final
    @override
    def draw_overview_debug(self, drawing: Drawing):
        self.draw_overview_debug_self(drawing)
        for child in self.children:
            child.draw_overview_debug(drawing)


@dataclass(kw_only=True)
class _SimulatorScene(_ContainerNode):
    def __post_init__(self):
        workspace = _WorkspaceNode()
        datum_board = _BoardNode(
            board_state=lambda s: BoardState(
                board=Board.load("datum"),
                position=s.datum_board_position,
                rotation=0,
            ),
        )
        boards = _WorkspaceBoardsNode()
        parts = _WorkspacePartsNode()
        bottom_camera = _BottomCameraNode()
        top_camera_frame = _CameraFrameNode(camera_pose=lambda s: s.top_camera.pose())
        nozzle_mark = _NozzleMarkNode()
        bottom_camera_frame = _CameraFrameNode(camera_pose=lambda s: s.bottom_camera.pose())
        left_nozzle: _NozzleNode = _NozzleNode(nozzle_state=lambda s: s.left_nozzle, color="#f00")
        right_nozzle: _NozzleNode = _NozzleNode(nozzle_state=lambda s: s.right_nozzle, color="#0f0")

        self.children = [
            workspace,
            datum_board,
            boards,
            parts,
            nozzle_mark,
            bottom_camera,
            top_camera_frame,
            bottom_camera_frame,
            left_nozzle,
            right_nozzle,
        ]


@dataclass(kw_only=True)
class _WorkspaceNode(_Node):
    @override
    def draw_top(self, drawing: Drawing):
        state = self.state
        bbox = state.limits_bbox().xy
        workspace_color = state.visualizer.workspace_color
        grid_color = state.visualizer.grid_color
        drawing.draw_rect(bbox, fill_color=workspace_color, stroke_color=grid_color, thickness=0.5)
        drawing.draw_grid(bbox.start, spacing=50, extents=bbox, stroke_color=grid_color, thickness=0.5)


@dataclass(kw_only=True)
class _BoardNode(_Node):
    board_state: StateFnOrValue[BoardState]

    @override
    def draw_top(self, drawing: Drawing):
        board_state = _reify(self.board_state, self.state)
        if not board_state.board:
            return

        img = board_state.board.image
        bb = board_state.posed_obb()
        _draw_image_helper(img, drawing.context, dst=bb)

    @override
    def draw_overview_debug(self, drawing: Drawing):
        board_state = _reify(self.board_state, self.state)
        if not board_state.board:
            return

        self.draw_top_debug(drawing)

        bb = board_state.posed_obb()
        drawing.draw_rotated_rect(bb, stroke_color="#f0f", thickness=0.5)
        drawing.draw_circle(*board_state.position, radius=3, stroke_color="#f0f", thickness=1)


@dataclass(kw_only=True)
class _WorkspaceBoardsNode(_Node):
    def _board_nodes(self):
        for board_state in self.state.boards:
            yield _BoardNode(board_state=board_state)

    @override
    def draw_top(self, drawing: Drawing):
        for node in self._board_nodes():
            node.draw_top(drawing)

    @override
    def draw_overview(self, drawing: Drawing):
        for node in self._board_nodes():
            node.draw_overview(drawing)

    @override
    def draw_overview_debug(self, drawing: Drawing):
        for node in self._board_nodes():
            node.draw_overview_debug(drawing)


@dataclass(kw_only=True)
class _WorkspacePartsNode(_Node):
    def _part_nodes(self):
        for part_state in self.state.parts:
            yield _PartNode(part_state=part_state)

    @override
    def draw_top(self, drawing: Drawing):
        for node in self._part_nodes():
            node.draw_top(drawing)

    @override
    def draw_overview(self, drawing: Drawing):
        for node in self._part_nodes():
            node.draw_overview(drawing)

    @override
    def draw_overview_debug(self, drawing: Drawing):
        for node in self._part_nodes():
            node.draw_overview_debug(drawing)


@dataclass(kw_only=True)
class _NozzleMarkNode(_Node):
    @override
    def draw_top(self, drawing: Drawing):
        circle = self.state.nozzle_mark_circle
        if not circle:
            return

        drawing.draw_rect(BBox2.create_center_and_size(circle[:2], (10, 10)), fill_color="#f2ff5e")
        drawing.draw_circle(*circle, fill_color="#333")


@dataclass(kw_only=True)
class _BottomCameraNode(_Node):
    def position(self) -> Vec2Like:
        return self.state.bottom_camera.position()

    @override
    def draw_top(self, drawing: Drawing):
        pos = self.position()
        drawing.draw_circle(*pos, radius=22, fill_color="#fff")
        drawing.draw_circle(*pos, radius=10, fill_color="#000")
        drawing.draw_circle(*pos, radius=6, fill_color="#333")
        drawing.draw_circle(*pos, radius=4, fill_color="#666")

    @override
    def draw_bottom(self, drawing: Drawing):
        drawing.draw_grid(self.position(), spacing=5, stroke_color="#fff2", thickness=0.1)

    @override
    def draw_bottom_debug(self, drawing: Drawing):
        drawing.draw_crosshairs(
            *self.position(),
            radius=100,
            stroke_color=colormaps.nth(colormaps.qualitative_light(), 0),
            thickness=0.02,
        )


@dataclass(kw_only=True)
class _CameraFrameNode(_Node):
    camera_pose: StateFnOrValue[CameraPose]
    color: Color = "#0f0"

    @override
    def draw_overview(self, drawing: Drawing):
        camera = _reify(self.camera_pose, self.state)
        color = self.color

        bb = BBox2(*camera.world_camera.reverse.map_points(((0, 0), camera.image_size)))
        thickness = 1
        drawing.draw_rect(bb, stroke_color=color, thickness=thickness)
        drawing.draw_crosshairs(*bb.center, radius=min(bb.size) * 0.25, stroke_color=color, thickness=thickness)


@dataclass(kw_only=True)
class _NozzleNode(_ContainerNode):
    _NOZZLE_PARTS: ClassVar[list[tuple[float, float, str]]] = [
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
    part: _PartNode = field(init=False)

    def __post_init__(self):
        self.part = _PartNode(part_state=lambda _: self.get_part_state())
        self.children = [self.part]

    def get_nozzle_state(self) -> NozzleState:
        return _reify(self.nozzle_state, self.state)

    def get_camera_position(self) -> Vec2:
        return self.state.bottom_camera.position()

    def get_part_state(self) -> PartState:
        return PartState(part=self.get_part(), pose_=self.get_part_transform())

    def get_part(self) -> Part | None:
        return self.get_nozzle_state().part

    def get_part_transform(self) -> Matrix3:
        return self.get_nozzle_state().part_transform()

    @override
    def draw_overview_self(self, drawing: Drawing):
        state = self.get_nozzle_state()
        drawing.draw_reticle(
            *state.tip_position(),
            radius=10,
            direction=state.rotation(),
            stroke_color=self.color,
            thickness=2,
        )

    @override
    def draw_bottom_self(self, drawing: Drawing):
        state = self.get_nozzle_state()
        camera_position = self.get_camera_position()
        ctx = drawing.context
        relative_position = state.position() - camera_position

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
        for d, z, c in self._NOZZLE_PARTS:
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

    @override
    def draw_bottom_debug_self(self, drawing: Drawing):
        state = self.get_nozzle_state()
        colors = iter(colormaps.qualitative_light())

        position = state.position()
        rotation = state.rotation()
        tip_position = state.tip_position()
        runout_circle = state.runout_circle
        runout_center = position + runout_circle[:2]
        runout_phase = state.runout_phase
        runout_phase_start = Angle(degrees=runout_phase).direction().scale(runout_circle[2])
        part_center = self.get_part_transform().map_origin()
        part_orbit_radius = (part_center - runout_center).magnitude()

        # Nozzle position
        c = next(colors)
        drawing.draw_crosshairs(
            *position,
            radius=0.2,
            stroke_color=c,
            thickness=0.1,
        )

        # Runout orbit
        c = next(colors)
        drawing.draw_circle(
            *runout_center,
            radius=0.05,
            stroke_color=c,
            thickness=0.1,
        )
        drawing.draw_circle(
            *runout_center,
            radius=runout_circle[2],
            stroke_color=c,
            thickness=0.1,
        )
        drawing.draw_circle(
            *runout_center + runout_phase_start,
            radius=0.2,
            stroke_color=c,
            thickness=0.1,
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

        # Part orbit
        drawing.draw_circle(
            *runout_center,
            radius=part_orbit_radius,
            stroke_color=next(colors),
            thickness=0.1,
        )

    def _matrix_for_z(self, z):
        return Matrix3([1, 0, 0, 0, 1, 0, 0, 0, (self.focal_length + z) / self.focal_length])


@dataclass(kw_only=True)
class _PartNode(_Node):
    part_state: StateFnOrValue[PartState]

    @override
    def draw_top(self, drawing: Drawing):
        part_state = _reify(self.part_state, self.state)
        part = part_state.part
        if not part:
            return

        image = part.top_image
        bb = part_state.posed_obb()
        _draw_image_helper(image, drawing.context, dst=bb)

    @override
    def draw_bottom(self, drawing: Drawing):
        part_state = _reify(self.part_state, self.state)
        part = part_state.part
        if not part:
            return

        image = part.bottom_image
        bb = part_state.posed_obb()
        _draw_image_helper(image, drawing.context, dst=bb)

    @override
    def draw_bottom_debug(self, drawing: Drawing):
        part_state = _reify(self.part_state, self.state)
        part = part_state.part
        if not part:
            return

        pose = part_state.pose()

        color = colormaps.nth(colormaps.qualitative_light(), 10)
        center = pose.map_origin()
        direction = pose.map_vector((1, 0))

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


def main():
    v = Visualizer()
    state = SimulatorState()
    # state.visualizer.show_debug_markers = True
    state.a_axis = 20
    state.b_axis = -20
    state.left_nozzle.set_part("QFN-16-1EP_3x3mm_P0.5mm_EP1.8x1.8mm", pick_offset=(0, 0), pick_rotation=0)
    state.boards.append(
        BoardState(
            board=Board.load("ftp"),
            position=(250, 200),
            rotation=5,
        )
    )
    state.parts.append(
        PartState(
            # part=Part.load("LQFP-32_5x5mm_P0.5mm"),
            part=Part.load("QFN-16-1EP_3x3mm_P0.5mm_EP1.8x1.8mm"),
            position=state.datum_board_position,
            rotation=20,
        )
    )
    state.top_camera.pixels_per_mm = 30

    state.x_axis, state.y_axis = state.datum_board_position
    v.render_top_camera(state).to_image().save("top_camera.png")
    v.render_overview(state).to_image().save("overview.png")

    state.x_axis, state.y_axis = state.bottom_camera.position() - state.left_nozzle.offset
    v.render_bottom_camera(state).to_image().save("bottom_camera.png")


if __name__ == "__main__":
    main()
