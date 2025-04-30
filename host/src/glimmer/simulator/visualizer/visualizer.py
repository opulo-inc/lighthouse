# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from glimmer.common.canvas2d import IImageBitmap
from glimmer.common.geometry import CameraPose, ImageSize
from glimmer.pnp._test_helpers import load_reference_placements
from glimmer.pnp.board_posed_placements import BoardPosedPlacements
from glimmer.simulator.state import Board, BoardState, SimulatorState
from glimmer.simulator.visualizer.helpers import create_drawing_from_camera
from glimmer.vision import VisionImage
from glimmer.vision.image_grid_chart import ImageGridChart

from .scenes import SimulatorScene

type ViewName = Literal["top", "bottom", "overview"]


@dataclass(kw_only=True)
class Visualizer:
    scene: SimulatorScene = field(default_factory=SimulatorScene)
    state: SimulatorState = field(default_factory=SimulatorState)

    def update(self, state: SimulatorState):
        self.state = state
        self.scene.update(self.state)

    def render_multiview(
        self, *, state: SimulatorState | None = None, image_size: ImageSize = (1024, 720 * 3 + 1024)
    ) -> IImageBitmap:
        top = self.render_top(state=state)
        bottom = self.render_bottom(state=state)
        board = self.render_board(state=state)
        overview = self.render_overview(state=state)

        w, h = image_size

        chart = ImageGridChart(columns=1, rows=4, cell_size=(w, h / 4), cell_have_labels=True)

        chart.draw_cell(
            0,
            0,
            image=top,
            label="top",
        )
        chart.draw_cell(
            0,
            1,
            image=bottom,
            label="bottom",
        )
        chart.draw_cell(
            0,
            2,
            image=board,
            label="board",
        )
        chart.draw_cell(
            0,
            3,
            image=overview,
            label="overview",
        )

        return chart.to_image()

    def render_top(self, *, state: SimulatorState | None = None) -> VisionImage:
        return self.render(state=state, view="top")

    def render_bottom(self, *, state: SimulatorState | None = None) -> VisionImage:
        return self.render(state=state, view="bottom")

    def render_overview(self, *, state: SimulatorState | None = None) -> VisionImage:
        return self.render(state=state, view="overview")

    def render_board(
        self,
        *,
        state: SimulatorState | None = None,
        board: BoardState | int = 0,
        render_size: ImageSize = (1024, 1024),
        padding: float = 5,
    ) -> VisionImage:
        state = state or self.state

        if isinstance(board, int):
            if state.boards:
                board = state.boards[board]
            else:
                return VisionImage.create_empty(name="no board")

        obb = board.posed_obb()
        bb = obb.bbox2d.grow(padding, padding)
        board_camera = CameraPose.create_from_bbox2_and_image_size(bb, image_size=render_size)

        return self.render(state=state, view="overview", camera_pose=board_camera)

    def render(
        self,
        *,
        view: ViewName,
        state: SimulatorState | None = None,
        camera_pose: CameraPose | None = None,
    ) -> VisionImage:
        state = state or self.state
        self.update(state)

        camera = camera_pose or self._create_camera_for_view(view)
        drawing = create_drawing_from_camera(camera)

        self.scene.draw(drawing=drawing, view=view)

        image = VisionImage(drawing, name=f"simulator-{view}", camera_pose=camera)
        return image

    def _create_camera_for_view(self, view: ViewName) -> CameraPose:
        match view:
            case "overview":
                return CameraPose.create_from_bbox2_and_image_size(
                    self.state.limits_bbox().xy,
                    image_size=self.state.visualizer.overview_render_size,
                )
            case "top":
                return self.state.top_camera.pose()
            case "bottom":
                return self.state.bottom_camera.pose()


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
    v.render_bottom(state=state).save("bottom_camera.png")

    state.set_left_nozzle_position(state.datum_board_position)
    state.drop_part(state.left_nozzle)

    state.set_xy(state.datum_board_position)
    v.render_top(state=state).save("top_camera.png")
    v.render(state=state, view="overview").save("overview.png")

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

    v.render_board(state=state, render_size=(2048, 2048)).save("board.png")

    v.render_multiview(state=state).save("multiview.png")


if __name__ == "__main__":
    main()
