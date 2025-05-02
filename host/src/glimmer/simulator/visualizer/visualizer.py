# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from glimmer.common.canvas2d import IImageBitmap
from glimmer.common.geometry import CameraPose, ImageSize
from glimmer.simulator.models import BoardModel, LumenModel
from glimmer.simulator.visualizer.helpers import create_drawing_from_camera
from glimmer.vision import VisionImage
from glimmer.vision.image_grid_chart import ImageGridChart

from .scenes import SimulatorScene

type ViewName = Literal["top", "bottom", "overview", "profile"]


@dataclass(kw_only=True)
class Visualizer:
    model: LumenModel
    scene: SimulatorScene = field(default_factory=SimulatorScene)

    def update(self, model: LumenModel):
        self.model = model
        self.scene.update(self.model)

    def render_multiview(
        self, *, state: LumenModel | None = None, image_size: ImageSize = (1024, 720 * 3 + 1024)
    ) -> IImageBitmap:
        top = self.render_top(state=state)
        bottom = self.render_bottom(state=state)
        profile = self.render_profile(state=state)
        board = self.render_board(state=state)
        overview = self.render_overview(state=state)

        w, h = image_size

        chart = ImageGridChart(columns=1, rows=5, cell_size=(w, h / 5), cell_have_labels=True)

        chart.draw_cell(0, 0, image=top, label="top")
        chart.draw_cell(0, 1, image=bottom, label="bottom")
        chart.draw_cell(0, 2, image=profile, label="profile")
        chart.draw_cell(0, 3, image=board, label="board")
        chart.draw_cell(0, 4, image=overview, label="overview")

        return chart.to_image()

    def render_top(self, *, state: LumenModel | None = None) -> VisionImage:
        return self.render(state=state, view="top")

    def render_bottom(self, *, state: LumenModel | None = None) -> VisionImage:
        return self.render(state=state, view="bottom")

    def render_overview(self, *, state: LumenModel | None = None) -> VisionImage:
        return self.render(state=state, view="overview")

    def render_profile(self, *, state: LumenModel | None = None) -> VisionImage:
        return self.render(state=state, view="profile")

    def render_board(
        self,
        *,
        state: LumenModel | None = None,
        board: BoardModel | int = 0,
        render_size: ImageSize = (1024, 1024),
        padding: float = 5,
    ) -> VisionImage:
        state = state or self.model

        if isinstance(board, int):
            if state.boards:
                board = state.boards[board]
            else:
                return VisionImage.create_empty(name="no board")

        obb = board.posed_obb()
        bb = obb.bbox2.grow(padding, padding)
        board_camera = CameraPose.create_from_bbox2_and_image_size(bb, image_size=render_size)

        return self.render(state=state, view="overview", camera_pose=board_camera)

    def render(
        self,
        *,
        view: ViewName,
        state: LumenModel | None = None,
        camera_pose: CameraPose | None = None,
    ) -> VisionImage:
        state = state or self.model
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
                    self.model.limits().xy,
                    image_size=self.model.visualizer.overview_render_size,
                )
            case "top":
                return self.model.top_camera.pose()
            case "bottom":
                return self.model.bottom_camera.pose()
            case "profile":
                return CameraPose.create_from_bbox2_and_image_size(
                    self.model.limits().xz,
                    image_size=(2000, 400),
                )
