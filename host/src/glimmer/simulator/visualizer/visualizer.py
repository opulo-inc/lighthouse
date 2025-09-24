# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from glimmer.common.canvas2d import IImageBitmap
from glimmer.common.geometry import CameraPose, ImageSize
from glimmer.common.itertools_ext import first
from glimmer.simulator.models import Board, Lumen
from glimmer.vision import VisionImage, filters
from glimmer.vision.image_grid_chart import ImageGridChart

from .helpers import create_drawing_from_camera
from .nodes import Context
from .scenes import SimulatorScene

type ViewName = Literal["top", "bottom", "overview", "profile"]


@dataclass(kw_only=True)
class Visualizer:
    lumen: Lumen
    context: Context = field(default_factory=Context)
    scene: SimulatorScene = field(default_factory=SimulatorScene)

    overview_render_size: ImageSize = (2000, 2000)

    def update(self, lumen: Lumen | None = None):
        self.lumen = lumen or self.lumen
        self.scene.update(self.lumen, self.context)

    def render_multiview(self, image_size: ImageSize = (1024, 720 * 3 + 1024)) -> IImageBitmap:
        top_view = self.render_top()
        bottom_view = self.render_bottom()
        profile_view = self.render_profile()
        overview = self.render_overview()

        if self.lumen.boards:
            board = first(self.lumen.boards)
            board_view = self.render_board(board)
        else:
            board_view = VisionImage.create_empty(name="no board")

        w, h = image_size

        chart = ImageGridChart(columns=1, rows=5, cell_size=(w, h / 5), cell_have_labels=True)

        chart.draw_cell(0, 0, image=top_view, label="top")
        chart.draw_cell(0, 1, image=bottom_view, label="bottom")
        chart.draw_cell(0, 2, image=profile_view, label="profile")
        chart.draw_cell(0, 3, image=board_view, label="board")
        chart.draw_cell(0, 4, image=overview, label="overview")

        return chart.to_image()

    def render_top(self) -> VisionImage:
        return self.render(view="top")

    def render_bottom(self) -> VisionImage:
        return self.render(view="bottom")

    def render_overview(self) -> VisionImage:
        return self.render(view="overview")

    def render_profile(self) -> VisionImage:
        return self.render(view="profile")

    def render_board(
        self,
        board: Board | str | None = None,
        *,
        render_size: ImageSize = (1024, 1024),
        padding: float = 5,
    ) -> VisionImage:
        match board:
            case None if not self.lumen.boards:
                return VisionImage.create_empty(name="no board")
            case None:
                board = first(self.lumen.boards.values())
            case str() as name:
                board = self.lumen.boards[name]
            case Board():
                pass

        obb = board.posed_obb()
        bb = obb.bbox2.grow(padding, padding)
        board_camera = CameraPose.create_from_bbox2_and_image_size(bb, image_size=render_size)

        return self.render(view="overview", camera_pose=board_camera)

    def render(
        self,
        *,
        view: ViewName,
        camera_pose: CameraPose | None = None,
    ) -> VisionImage:
        self.update(self.lumen)

        camera = camera_pose or self._create_camera_for_view(view)
        drawing = create_drawing_from_camera(camera)

        self.scene.draw(drawing=drawing, view=view)

        image = VisionImage(drawing, name=f"simulator-{view}", camera_pose=camera)

        self._apply_filters_for_view(image, view)

        return image

    def _create_camera_for_view(self, view: ViewName) -> CameraPose:
        match view:
            case "overview":
                return CameraPose.create_from_bbox2_and_image_size(
                    self.lumen.limits().xy,
                    image_size=self.overview_render_size,
                )
            case "top":
                return self.lumen.top_camera.pose()
            case "bottom":
                return self.lumen.bottom_camera.pose()
            case "profile":
                return CameraPose.create_from_bbox2_and_image_size(
                    self.lumen.limits().xz,
                    image_size=(2000, 400),
                )

    def _apply_filters_for_view(self, image: VisionImage, view: ViewName):
        match view:
            case "overview" | "profile":
                return
            case "top":
                camera = self.lumen.top_camera
            case "bottom":
                camera = self.lumen.bottom_camera

        if camera.gamma is not False:
            filters.adjust_gamma(image, gamma=camera.gamma)

        shot_noise, gaussian_noise, speckle_noise = camera.shot_noise, camera.gaussian_noise, camera.speckle_noise
        if any((shot_noise, gaussian_noise, speckle_noise)):
            filters.add_camera_noise(
                image,
                shot_noise=shot_noise or 0,
                gaussian_noise=gaussian_noise or 0,
                speckle_noise=speckle_noise or 0,
            )
