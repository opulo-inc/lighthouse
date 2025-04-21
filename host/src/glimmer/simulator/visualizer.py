# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from glimmer.common import colormaps, resources
from glimmer.common.canvas2d import Canvas, Color
from glimmer.common.canvas2d.skia import SkiaSVGImage
from glimmer.common.geometry import Angle, BBox2D, CameraPose, Matrix3, Vec2D, Vec2DLike
from glimmer.common.geometry.circle import TupleXYR
from glimmer.simulator.lumen_simulator import LumenSimulatorState
from glimmer.vision.drawing import Drawing
from glimmer.vision.image import VisionImage

_M3_BOLT_HEAD_IMG = SkiaSVGImage.load(resources.resources_path("m3-bolt-head.svg"))


class Visualizer:
    def __init__(self, config: Config | None = None):
        super().__init__()
        self.config = config or Config()
        self._top_scene = _TopScene(self.config)
        self._bottom_scene = _BottomScene(self.config)

    def _create_canvas(self, pose: CameraPose):
        w, h = pose.image_size
        matrix = pose.world_camera.forward
        canvas = Canvas(w, h)
        ctx = canvas.get_context()
        ctx.fill_rect(0, 0, w, h)
        ctx.set_transform(*matrix.to_affine())
        return Drawing(ctx)

    def render_overview(self, state: LumenSimulatorState):
        bb = state.limits_bbox().xy
        overview_camera = CameraPose.create_from_known_properties(
            position=bb.center,
            image_size=self.config.workspace_render_size,
            pixels_per_mm=max(self.config.workspace_render_size) / max(bb.size),
            flip_y=True,
        )

        drawing = self._create_canvas(overview_camera)
        self._top_scene.draw(drawing, state, draw_cameras=True, draw_nozzles=True)
        return drawing.context.canvas

    def render_top_camera(self, state: LumenSimulatorState):
        pose = state.top_camera_pose()
        drawing = self._create_canvas(pose)
        self._top_scene.draw(drawing, state)
        return drawing.context.canvas

    def render_bottom_camera(self, state: LumenSimulatorState):
        pose = state.bottom_camera_pose()
        drawing = self._create_canvas(pose)
        self._bottom_scene.draw(drawing, state)
        return drawing.context.canvas

    def capture_top_image(self, state: LumenSimulatorState):
        return VisionImage(self.render_top_camera(state), camera_pose=state.top_camera_pose())

    def capture_bottom_image(self, state: LumenSimulatorState):
        return VisionImage(self.render_bottom_camera(state), camera_pose=state.bottom_camera_pose())


@dataclass
class Colors:
    debug: Color = "#f0f"
    workspace: Color = "#111"
    grid: Color = "#fff7"
    enig: Color = "#ff0"
    black_soldermask: Color = (0.3, 0.3, 0.3, 1)
    black_soldermask_no_copper: Color = (0.2, 0.2, 0.2, 1)
    white_silkscreen: Color = "#fff"


@dataclass
class Config:
    workspace_render_size: tuple[int, int] = (2000, 2000)
    colors: Colors = field(default_factory=Colors)
    show_debug_markers: bool = False


class _TopScene:
    def __init__(self, config: Config):
        super().__init__()
        self.config = config

    def draw(
        self, drawing: Drawing, state: LumenSimulatorState, *, draw_cameras: bool = False, draw_nozzles: bool = False
    ):
        self._draw_workspace(drawing, bbox=state.limits_bbox().xy)
        self._draw_datum_board(drawing, position=state.datum_board_position)
        self._draw_bottom_camera(drawing, position=state.bottom_camera_position)

        if state.nozzle_mark_circle is not None:
            self._draw_nozzle_mark(drawing, state.nozzle_mark_circle)

        if draw_nozzles:
            self._draw_nozzle(
                drawing,
                position=state.left_position(),
                rotation=state.a_axis,
                runout=state.left_runout(),
                color="#f00",
            )
            self._draw_nozzle(
                drawing,
                position=state.right_position(),
                rotation=state.b_axis,
                runout=state.right_runout(),
                color="#0f0",
            )

        if draw_cameras:
            self._draw_camera_frame(drawing, camera=state.top_camera_pose())
            self._draw_camera_frame(drawing, camera=state.bottom_camera_pose())

    def _draw_workspace(self, drawing: Drawing, bbox: BBox2D):
        drawing.draw_rect(
            bbox, fill_color=self.config.colors.workspace, stroke_color=self.config.colors.grid, thickness=0.5
        )
        drawing.draw_grid(bbox.start, spacing=50, extents=bbox, stroke_color=self.config.colors.grid, thickness=0.5)

    def _draw_datum_board(self, drawing: Drawing, position: Vec2DLike):
        cfg = self.config
        silk = cfg.colors.white_silkscreen
        mask_copper = cfg.colors.black_soldermask
        mask_no_copper = cfg.colors.black_soldermask_no_copper
        enig = cfg.colors.enig

        ctx = drawing.context
        ctx.save()
        ctx.translate(*position)

        # Board shape
        drawing.draw_polygon(
            [
                (20, 10),
                (40, -10),
                (40, -20),
                (35, -25),
                (25, -25),
                (15, -15),
                (-15, -15),
                (-25, -25),
                (-35, -25),
                (-40, -20),
                (-40, -10),
                (-20, 10),
            ],
            fill_color=mask_copper,
        )

        # Central circles
        drawing.draw_circle(0, 0, 2.4, stroke_color=silk, thickness=0.339)
        drawing.draw_circle(0, 0, 4, stroke_color=silk, thickness=0.150)

        # Central orientation markers
        thickness_h = 0.339 / 2
        drawing.draw_rect(((1.6, -thickness_h), (2.8, thickness_h)), fill_color=silk)
        drawing.draw_rect(((-thickness_h, -1.6), (thickness_h, -2.8)), fill_color=silk)
        drawing.draw_rect(((-2.8, -thickness_h), (0, thickness_h)), fill_color=silk)
        drawing.draw_rect(((-thickness_h, 0), (thickness_h, 2.8)), fill_color=silk)

        # Grid lines
        lines = [
            ((-10, 5), (10, 5)),
            ((-10, 0), (-4, 0)),
            ((4, 0), (10, 0)),
            ((-10, -5), (10, -5)),
            ((-10, -10), (10, -10)),
            ((-10, 5), (-10, -10)),
            ((-5, 5), (-5, -10)),
            ((0, 5), (0, 4)),
            ((0, -4), (0, -10)),
            ((5, 5), (5, -10)),
            ((10, 5), (10, -10)),
        ]
        for line in lines:
            drawing.draw_polyline(line, stroke_color=silk, thickness=0.150)

        fiducials = [
            # Central (homing) fiducial
            (0, 0, 0.5, 1.0),
            # Corners
            (-10, 5, 0.5, 1.5),
            (10, 5, 0.5, 1.5),
            (-10, -10, 0.5, 1.5),
            (10, -10, 0.5, 1.5),
            # Two small fiducials on the "wings"
            (-35, -20, 0.5, 1.5),
            (35, -20, 0.5, 1.5),
        ]

        for fiducial in fiducials:
            self._draw_fiducial(
                drawing,
                *fiducial,
                copper_color=enig,
                mask_color=mask_no_copper,
            )

        # Reference circles on the "wings"
        drawing.draw_circle(22.5, -7.5, 2.5, fill_color=silk)
        drawing.draw_circle(-22.5, -7.5, 2.5, fill_color=enig)

        ctx.restore()

    def _draw_fiducial(self, drawing: Drawing, x, y, radius, clearance, *, copper_color, mask_color):
        drawing.draw_circle(x, y, clearance, fill_color=mask_color)
        drawing.draw_circle(x, y, radius, fill_color=copper_color)

    def _draw_bottom_camera(self, drawing: Drawing, position: Vec2DLike):
        drawing.draw_circle(*position, radius=22, fill_color="#fff")
        drawing.draw_circle(*position, radius=10, fill_color="#000")
        drawing.draw_circle(*position, radius=6, fill_color="#333")
        drawing.draw_circle(*position, radius=4, fill_color="#666")

    def _draw_nozzle(self, drawing: Drawing, position: Vec2D, rotation: float, runout: Vec2D, color: Color):
        direction = Angle(degrees=rotation)
        drawing.draw_reticle(*position, radius=10, direction=direction, stroke_color=color, thickness=2)

    def _draw_nozzle_mark(self, drawing: Drawing, circle: TupleXYR):
        drawing.draw_rect(BBox2D.create_center_and_size(circle[:2], (10, 10)), fill_color="#f2ff5e")
        drawing.draw_circle(*circle, fill_color="#333")

    def _draw_camera_frame(self, drawing: Drawing, camera: CameraPose):
        bb = BBox2D(*camera.world_camera.reverse.map_points(((0, 0), camera.image_size)))
        thickness = 1
        color = self.config.colors.debug
        drawing.draw_rect(bb, stroke_color=color, thickness=thickness)
        drawing.draw_crosshairs(*bb.center, radius=min(bb.size) * 0.25, stroke_color=color, thickness=thickness)


class _BottomScene:
    def __init__(self, config: Config):
        super().__init__()
        self.config = config
        self.left_nozzle = Nozzle()

    def draw(self, drawing: Drawing, state: LumenSimulatorState):
        self._draw_grid(drawing, state.bottom_camera_position)

        self.left_nozzle.camera_position = state.bottom_camera_position
        self.left_nozzle.position = state.left_position()
        self.left_nozzle.rotation = state.left_rotation()
        self.left_nozzle.runout_at_tip = state.left_runout()
        self.left_nozzle.runout_circle = state.left_runout_circle
        self.left_nozzle.runout_phase = state.left_runout_phase
        self.left_nozzle.draw_bottom(drawing)

        if state.left_part == "sot-223":
            transform = state.left_part_transform()
            self._draw_sot_233(
                drawing,
                transform,
            )

        if self.config.show_debug_markers:
            self._draw_debug_markers(drawing, state)

    def _draw_debug_markers(self, drawing: Drawing, state: LumenSimulatorState):
        colors = iter(colormaps.qualitative_light())

        # Nozzle
        position = state.left_position()
        runout_circle = state.left_runout_circle
        runout_center = position + runout_circle[:2]

        # Part
        part_transform = state.left_part_transform()
        part_center = part_transform.map_origin()
        part_direction = part_transform.map_vector((1, 0))
        part_orbit_radius = (part_center - runout_center).magnitude()

        drawing.draw_circle(
            *runout_center,
            radius=part_orbit_radius,
            stroke_color=next(colors),
            thickness=0.1,
        )
        drawing.draw_reticle(
            *part_center,
            radius=1.2,
            direction=part_direction,
            feature_size=0.3,
            stroke_color=next(colors),
            thickness=0.1,
        )

        # Crosshairs
        drawing.draw_crosshairs(*state.bottom_camera_position, radius=100, stroke_color="#f00", thickness=0.02)

    def _draw_grid(self, drawing: Drawing, center: Vec2DLike):
        drawing.draw_grid(center, spacing=5, stroke_color="#fff2", thickness=0.1)

    def _draw_sot_233(self, drawing: Drawing, transform: Matrix3):
        # NOTE: I put in the coordinates below 90 degrees off, lol, this corrects that.
        transform = transform @ Matrix3.create_rotation(-90)

        body_color = "#000a"
        pin_color = "#fff"
        b_w = 6.5
        b_h = 3.6
        p_w = 0.8
        p_h = 1.75
        p_sp = 2.3
        p4_w = 3
        p4_h = 1.75

        drawing.context.save()
        t0 = Matrix3.create_from_affine(*drawing.context.get_transform())
        drawing.context.set_transform(*(t0 @ transform).to_affine())

        drawing.draw_rect(
            BBox2D.create_center_and_size((0, 0), (b_w, b_h)),
            fill_color=body_color,
        )
        drawing.draw_rect(
            BBox2D.create_center_and_size((0, b_h / 2 + p4_h / 2), (p4_w, p4_h)),
            fill_color=pin_color,
        )
        for p in (-1, 0, 1):
            drawing.draw_rect(
                BBox2D.create_center_and_size((p * p_sp, -(b_h / 2 + p_h / 2)), (p_w, p_h)),
                fill_color=pin_color,
            )

        drawing.context.restore()


@dataclass(kw_only=True)
class Nozzle:
    _nozzle_parts: ClassVar[list[tuple[float, float, str]]] = [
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
    focal_length: float = 50
    runout_at_tip: Vec2DLike = (0, 0)
    camera_position: Vec2DLike = (0, 0)
    position: Vec2DLike = (0, 0)
    rotation: Angle | float = 0
    runout_circle: TupleXYR = (0, 0, 0)
    runout_phase: Angle | float = 0

    def draw_bottom(self, drawing: Drawing):
        ctx = drawing.context
        relative_position = Vec2D.create(self.position) - Vec2D.create(self.camera_position)

        ctx.save()
        ctx.translate(*self.camera_position)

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
        for d, z, c in self._nozzle_parts:
            m3 = self._matrix_for_z(z)
            r = m3.map_radius(d / 2)
            runout = m3.map_vector(self.runout_at_tip)
            xy = relative_position + runout

            x_, y_ = m3.map_point(xy)

            ctx.begin_path()
            ctx.circle(x_, y_, r)
            ctx.fill_style = c
            ctx.fill()

        ctx.restore()

    def draw_bottom_debug(self, drawing: Drawing):
        colors = iter(colormaps.qualitative_light())

        # Nozzle
        position = Vec2D.create(self.position)
        rotation = Angle(degrees=self.rotation)
        tip_position = Vec2D.create(self.position) + Vec2D.create(self.runout_at_tip)
        runout_circle = self.runout_circle
        runout_center = position + runout_circle[:2]
        runout_phase = self.runout_phase
        runout_phase_start = Angle(degrees=runout_phase).direction().scale(runout_circle[2])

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

    def _matrix_for_z(self, z):
        return Matrix3([1, 0, 0, 0, 1, 0, 0, 0, (self.focal_length + z) / self.focal_length])


if __name__ == "__main__":
    v = Visualizer(Config(show_debug_markers=True))
    state = LumenSimulatorState(
        a_axis=20,
        b_axis=-20,
        left_part="sot-223",
        left_pick_offset=(0, 0),
        left_pick_rotation=0,
    )
    state.x_axis, state.y_axis = state.datum_board_position
    v.render_overview(state).to_image().save("overview.png")
    v.render_top_camera(state).to_image().save("top_camera.png")
    v.render_bottom_camera(state).to_image().save("bottom_camera.png")
