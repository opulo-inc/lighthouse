# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field

from glimmer.common.canvas2d import Canvas, Color
from glimmer.common.math import BBox2D, Vec2D
from glimmer.simulator.lumen_simulator import LumenSimulatorState
from glimmer.vision import CameraPose
from glimmer.vision.drawing import Drawing


class Visualizer:
    def __init__(self, config: Config):
        super().__init__()
        self.config = config
        self.overview_camera_pose = CameraPose.create_from_known_properties(
            position=(self.config.workspace_size.x / 2, self.config.workspace_size.y / 2),
            image_size=self.config.workspace_render_size,
            pixels_per_mm=max(self.config.workspace_render_size) / max(self.config.workspace_size),
            flip_y=True,
        )
        self.top_camera_pose = CameraPose.create_from_known_properties(
            position=(0, 0),
            image_size=self.config.top_camera_image_size,
            pixels_per_mm=self.config.top_camera_pixels_per_mm,
            flip_y=True,
        )
        self._top_scene = _TopScene(self.config)

    def _create_canvas(self, pose: CameraPose):
        w, h = pose.image_size
        matrix = pose.world_camera.forward
        canvas = Canvas(w, h)
        ctx = canvas.get_context()
        ctx.set_transform(*matrix.to_affine())
        return Drawing(ctx)

    def current_top_camera_pose(self):
        return self.top_camera_pose.with_position(Vec2D(state.x_axis, state.y_axis))

    def render_overview(self, state: LumenSimulatorState):
        drawing = self._create_canvas(self.overview_camera_pose)
        self._top_scene.draw(drawing, self.current_top_camera_pose())
        return drawing.context.canvas

    def render_top_camera(self, state: LumenSimulatorState):
        pose = self.current_top_camera_pose()
        drawing = self._create_canvas(pose)
        self._top_scene.draw(drawing)
        return drawing.context.canvas

    def render_bottom_camera(self):
        pass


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
    workspace_size: Vec2D = field(default_factory=lambda: Vec2D(433, 487))
    workspace_render_size: tuple[int, int] = (1000, 1000)
    top_camera_image_size: tuple[int, int] = (1280, 720)
    top_camera_pixels_per_mm: float = 75
    datum_board_position: Vec2D = field(default_factory=lambda: Vec2D(210, 180))
    colors: Colors = field(default_factory=Colors)


class _TopScene:
    def __init__(self, config: Config):
        super().__init__()
        self.config = config

    def draw(self, drawing: Drawing, top_camera_pose: CameraPose | None = None):
        self._draw_workspace(drawing)
        self._draw_datum_board(drawing)
        if top_camera_pose:
            self._draw_camera_frame(drawing, top_camera_pose)

    def _draw_workspace(self, drawing: Drawing):
        size = self.config.workspace_size
        drawing.draw_rect(((0, 0), size), fill_color=self.config.colors.workspace)
        drawing.draw_grid((0, 0), spacing=50, stroke_color=self.config.colors.grid, thickness=0.5)

    def _draw_datum_board(self, drawing: Drawing):
        cfg = self.config
        x, y = cfg.datum_board_position
        silk = cfg.colors.white_silkscreen
        mask_copper = cfg.colors.black_soldermask
        mask_no_copper = cfg.colors.black_soldermask_no_copper
        enig = cfg.colors.enig

        ctx = drawing.context
        ctx.save()
        ctx.translate(x, y)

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
        drawing.draw_circle(-22.5, -7.5, 2.5, fill_color=silk)
        drawing.draw_circle(22.5, -7.5, 2.5, fill_color=enig)

        ctx.restore()

    def _draw_fiducial(self, drawing: Drawing, x, y, radius, clearance, *, copper_color, mask_color):
        drawing.draw_circle(x, y, clearance, fill_color=mask_color)
        drawing.draw_circle(x, y, radius, fill_color=copper_color)

    def _draw_camera_frame(self, drawing: Drawing, camera: CameraPose):
        bb = BBox2D(*camera.world_camera.reverse.map_points(((0, 0), camera.image_size)))
        drawing.draw_rect(bb, stroke_color=self.config.colors.debug, thickness=0.5)


if __name__ == "__main__":
    v = Visualizer(Config())
    state = LumenSimulatorState(
        x_axis=v.config.datum_board_position[0],
        y_axis=v.config.datum_board_position[1],
    )
    v.render_overview(state).to_image().save("overview.png")
    v.render_top_camera(state).to_image().save("top_camera.png")
