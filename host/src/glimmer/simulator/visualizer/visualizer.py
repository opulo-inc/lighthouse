# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common.canvas2d import Canvas
from glimmer.common.geometry import CameraPose, ImageSize
from glimmer.pnp._test_helpers import load_reference_placements
from glimmer.pnp.board_posed_placements import BoardPosedPlacements
from glimmer.simulator.state import Board, BoardState, SimulatorState
from glimmer.vision import Drawing, VisionImage

from .scenes import SimulatorScene


class Visualizer:
    def __init__(self):
        super().__init__()
        self.scene = SimulatorScene()

    def _create_canvas(self, pose: CameraPose):
        w, h = pose.image_size
        matrix = pose.world_camera.forward
        canvas = Canvas(w, h)
        ctx = canvas.get_context()
        ctx.fill_rect(0, 0, w, h)
        ctx.set_transform(*matrix.to_affine())
        return Drawing(ctx)

    def render_overview(self, state: SimulatorState):
        overview_camera = CameraPose.create_from_bbox2_and_image_size(
            state.limits_bbox().xy,
            image_size=state.visualizer.overview_render_size,
        )

        drawing = self._create_canvas(overview_camera)

        self.scene.update(state)
        self.scene.draw_overview(drawing)

        if state.visualizer.show_debug_markers:
            self.scene.draw_overview_debug(drawing)

        return drawing.context.canvas

    def render_top_camera(self, state: SimulatorState):
        pose = state.top_camera.pose()
        drawing = self._create_canvas(pose)

        self.scene.update(state)
        self.scene.draw_top(drawing)

        if state.visualizer.show_debug_markers:
            self.scene.draw_top_debug(drawing)

        return drawing.context.canvas

    def render_bottom_camera(self, state: SimulatorState):
        pose = state.bottom_camera.pose()
        drawing = self._create_canvas(pose)

        self.scene.update(state)
        self.scene.draw_bottom(drawing)

        if state.visualizer.show_debug_markers:
            self.scene.draw_bottom_debug(drawing)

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
        board_camera = CameraPose.create_from_bbox2_and_image_size(bb, image_size=render_size)
        drawing = self._create_canvas(board_camera)

        self.scene.update(state)
        self.scene.draw_top(drawing)

        return VisionImage(drawing.context.canvas, camera_pose=board_camera)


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
            rotation=15,
        )
    )
    # state.parts.append(
    #     PartState(
    #         # part=Part.load("LQFP-32_5x5mm_P0.5mm"),
    #         part=Part.load("QFN-16-1EP_3x3mm_P0.5mm_EP1.8x1.8mm"),
    #         position=state.datum_board_position,
    #         rotation=20,
    #     )
    # )
    state.top_camera.pixels_per_mm = 30

    # state.x_axis, state.y_axis = state.datum_board_position
    # v.render_top_camera(state).to_image().save("top_camera.png")
    # v.render_overview(state).to_image().save("overview.png")

    state.set_left_nozzle_position(state.bottom_camera.position())
    v.render_bottom_camera(state).to_image().save("bottom_camera.png")

    state.set_left_nozzle_position(state.datum_board_position)
    state.drop_part(state.left_nozzle)

    state.set_xy(state.datum_board_position)
    v.render_top_camera(state).to_image().save("top_camera.png")
    v.render_overview(state).to_image().save("overview.png")

    ###

    placements = load_reference_placements()
    board_pose = state.boards[0].pose()
    posed_placements = BoardPosedPlacements(board_pose=board_pose, placements=placements)

    for placement in posed_placements:
        state.left_nozzle.set_part(part="D_0603_1608Metric")
        state.set_left_nozzle_position(placement.world_position())
        # state.a_axis = board_pose.rotation.degrees + placement.rotation.degrees
        state.a_axis = placement.world_rotation().degrees
        state.drop_part(state.left_nozzle)

    v.capture_board_view(state, render_size=(2048, 2048)).save("board.png")


if __name__ == "__main__":
    main()
