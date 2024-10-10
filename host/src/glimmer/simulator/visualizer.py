# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import dataclasses

from glimmer.common.canvas2d import CanvasRenderingContext2D, Color, SkiaCanvas
from glimmer.simulator.lumen_simulator import LumenSimulatorState

type Coord2D = tuple[float, float]


@dataclasses.dataclass
class Colors:
    debug: Color = (1, 0, 1, 1)
    workspace: Color = (0.1, 0.1, 0.1, 1)
    grid: Color = (1, 1, 1, 0.5)
    enig: Color = (1, 1, 0, 1)
    black_soldermask: Color = (0.3, 0.3, 0.3, 1)
    black_soldermask_no_copper: Color = (0.2, 0.2, 0.2, 1)
    white_silkscreen: Color = (1.0, 1.0, 1.0, 1.0)


@dataclasses.dataclass
class Config:
    workspace_size: Coord2D = (433, 487)
    datum_board_location: Coord2D = (218.198, 187.419)
    top_camera_size: Coord2D = (19, 11)
    colors: Colors = dataclasses.field(default_factory=Colors)


def _workspace_to_world(workspace_size: tuple[float, float], x, y) -> Coord2D:
    return (x, workspace_size[1] - y)


def _transform_to_workspace(ctx: CanvasRenderingContext2D, workspace_size: Coord2D):
    ctx.translate(0, workspace_size[1])
    ctx.scale(1, -1)


def _set_camera(ctx: CanvasRenderingContext2D, workspace_size: Coord2D, cx: float, cy: float, w: float, h: float):
    cx, cy = _workspace_to_world(workspace_size, cx, cy)
    ctx.set_camera(cx, cy, w, h)


def _draw_grid(ctx: CanvasRenderingContext2D, w, h, *, step, color):
    ctx.line_width = 0.5
    ctx.stroke_style = color
    ctx.line_dash = [1, 4]

    ctx.begin_path()
    for n in range(1, round(w / step)):
        ctx.move_to(n * step, 0)
        ctx.line_to(n * step, h)
    for n in range(1, round(h / step)):
        ctx.move_to(0, n * step)
        ctx.line_to(w, n * step)
    ctx.stroke()


def _draw_fiducial(ctx: CanvasRenderingContext2D, x, y, *, radius, clearance, copper_color, mask_color):
    ctx.fill_style = mask_color
    ctx.begin_path()
    ctx.circle(x, y, clearance)
    ctx.fill()

    ctx.fill_style = copper_color
    ctx.begin_path()
    ctx.circle(x, y, radius)
    ctx.fill()


def _render_workspace(ctx: CanvasRenderingContext2D, cfg: Config):
    ctx.save()

    _transform_to_workspace(ctx, cfg.workspace_size)
    w, h = cfg.workspace_size
    ctx.fill_style = cfg.colors.workspace
    ctx.fill_rect(0, 0, w, h)
    _draw_grid(ctx, w, h, step=50, color=cfg.colors.grid)

    ctx.restore()


def _render_datum_board(ctx: CanvasRenderingContext2D, cfg: Config):
    x, y = cfg.datum_board_location

    ctx.save()
    _transform_to_workspace(ctx, cfg.workspace_size)
    ctx.translate(x, y)

    # Background
    ctx.begin_path()
    ctx.polygon(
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
    )
    ctx.fill_style = cfg.colors.black_soldermask
    ctx.fill()

    # Smallest circle
    ctx.begin_path()
    ctx.circle(0, 0, 2.4)
    ctx.stroke_style = cfg.colors.white_silkscreen
    ctx.line_width = 0.339
    ctx.stroke()

    # Outer circle
    ctx.begin_path()
    ctx.circle(0, 0, 4)
    ctx.line_width = 0.150
    ctx.stroke()

    # Grid lines
    ctx.begin_path()
    ctx.line_segment(-10, 5, 10, 5)
    ctx.line_segment(-10, 0, -4, 0)
    ctx.line_segment(4, 0, 10, 0)
    ctx.line_segment(-10, -5, 10, -5)
    ctx.line_segment(-10, -10, 10, -10)
    ctx.line_segment(-10, 5, -10, -10)
    ctx.line_segment(-5, 5, -5, -10)
    ctx.line_segment(0, 5, 0, 4)
    ctx.line_segment(0, -4, 0, -10)
    ctx.line_segment(5, 5, 5, -10)
    ctx.line_segment(10, 5, 10, -10)
    ctx.line_width = 0.150
    ctx.stroke()

    # Inner fiducial
    _draw_fiducial(
        ctx,
        0,
        0,
        radius=0.5,
        clearance=1.0,
        copper_color=cfg.colors.enig,
        mask_color=cfg.colors.black_soldermask_no_copper,
    )

    # Corner fiducials
    _draw_fiducial(
        ctx,
        -10,
        5,
        radius=0.5,
        clearance=1.5,
        copper_color=cfg.colors.enig,
        mask_color=cfg.colors.black_soldermask_no_copper,
    )
    _draw_fiducial(
        ctx,
        10,
        5,
        radius=0.5,
        clearance=1.5,
        copper_color=cfg.colors.enig,
        mask_color=cfg.colors.black_soldermask_no_copper,
    )
    _draw_fiducial(
        ctx,
        -10,
        -10,
        radius=0.5,
        clearance=1.5,
        copper_color=cfg.colors.enig,
        mask_color=cfg.colors.black_soldermask_no_copper,
    )
    _draw_fiducial(
        ctx,
        10,
        -10,
        radius=0.5,
        clearance=1.5,
        copper_color=cfg.colors.enig,
        mask_color=cfg.colors.black_soldermask_no_copper,
    )

    # Outer fiducials
    _draw_fiducial(
        ctx,
        -35,
        -20,
        radius=0.5,
        clearance=1.5,
        copper_color=cfg.colors.enig,
        mask_color=cfg.colors.black_soldermask_no_copper,
    )
    _draw_fiducial(
        ctx,
        35,
        -20,
        radius=0.5,
        clearance=1.5,
        copper_color=cfg.colors.enig,
        mask_color=cfg.colors.black_soldermask_no_copper,
    )

    # Reference circles
    ctx.begin_path()
    ctx.circle(-22.5, -7.5, 2.5)
    ctx.fill_style = cfg.colors.white_silkscreen
    ctx.fill()

    ctx.begin_path()
    ctx.circle(22.5, -7.5, 2.5)
    ctx.fill_style = cfg.colors.enig
    ctx.fill()

    ctx.restore()


def _render_camera_frame(ctx: CanvasRenderingContext2D, cfg: Config, name, x, y, w, h):
    cx, cy = _workspace_to_world(cfg.workspace_size, x, y)
    left, top = -w / 2, -h / 2

    ctx.save()
    ctx.translate(cx, cy)

    ctx.line_width = 0.15
    ctx.stroke_style = cfg.colors.debug
    ctx.stroke_rect(left, top, w, h)

    ctx.fill_text(f"{name} ({x:0.2f},{y:0.2f})", left + 0.1, top + 0.5)

    ctx.restore()


def _render_top_camera_frame(ctx: CanvasRenderingContext2D, cfg: Config, state: LumenSimulatorState):
    _render_camera_frame(ctx, cfg, "Top Camera", float(state.x_axis), float(state.y_axis), *cfg.top_camera_size)


def _setup_canvas_and_ctx(config: Config, size: tuple[int, int], camera: tuple[float, float, float, float]):
    canvas = SkiaCanvas(*size)
    ctx = canvas.get_context()
    _set_camera(ctx, config.workspace_size, *camera)
    return canvas, ctx


class Visualizer:
    def __init__(self, config: Config):
        super().__init__()
        self.config = config

    def render_overview(self, state: LumenSimulatorState, canvas_size=(1280, 720)):
        x, y = (x / 2 for x in self.config.workspace_size)
        w, h = self.config.workspace_size
        camera = (x, y, w, h)

        canvas, ctx = _setup_canvas_and_ctx(self.config, canvas_size, camera)

        _render_workspace(ctx, self.config)
        _render_datum_board(ctx, self.config)
        _render_top_camera_frame(ctx, self.config, state)

        return canvas

    def render_top_camera(self, state: LumenSimulatorState, canvas_size=(1280, 720)):
        x, y = (float(state.x_axis), float(state.y_axis))
        w, h = self.config.top_camera_size
        camera = (x, y, w, h)

        canvas, ctx = _setup_canvas_and_ctx(self.config, canvas_size, camera)

        _render_workspace(ctx, self.config)
        _render_datum_board(ctx, self.config)
        _render_top_camera_frame(ctx, self.config, state)

        return canvas

    def render_bottom_camera(self):
        pass


if __name__ == "__main__":
    v = Visualizer(Config())
    state = LumenSimulatorState()
    v.render_overview(state).get_snapshot().save("overview.png")
    v.render_top_camera(state).get_snapshot().save("top_camera.png")
