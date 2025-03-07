# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Extensions to ground_truth for testing performance against datasets of varying exposure and light intensity."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from glimmer.vision import Annotator, CameraPose, ImageGridChart, filters
from glimmer.vision.ground_truth import IArgs, IGroundTruth, IResult, ResultSet


@dataclass(slots=True, kw_only=True, frozen=True)
class LightExposureDataset[GroundTruthT: IGroundTruth]:
    camera: CameraPose
    exposure_values: list[int]
    light_values: list[int]
    items: dict[tuple[int, int], GroundTruthT]

    def ground_truth_set(self) -> Sequence[GroundTruthT]:
        return list(self.items.values())

    def get(self, light: int, exposure: int) -> GroundTruthT:
        return self.items[(light, exposure)]

    def grid_chart(self, *, scale: float = 1 / 6):
        chart = self.create_grid_chart(scale=scale)
        for x, light in enumerate(self.light_values):
            for y, exposure in enumerate(self.exposure_values):
                chart.add_image(self.get(light, exposure).image, x, y)
        return chart.draw()

    def histogram_grid_chart(self, *, scale: float = 1 / 6, bins: int = 32):
        chart = self.create_grid_chart(scale=scale)
        for x, light in enumerate(self.light_values):
            for y, exposure in enumerate(self.exposure_values):
                item = self.get(light, exposure)
                ann = Annotator.create(width=item.image.width, height=item.image.height)
                ann.draw_histogram(filters.histogram(item.image, bins=bins))
                chart.add_image(ann, x, y)

        return chart.draw()

    def create_grid_chart(self, *, scale: float = 1 / 6):
        img0 = next(iter(self.items.values())).image
        src_w, src_h = img0.width, img0.height
        scaled_w, scaled_h = src_w * scale, src_h * scale
        return ImageGridChart(
            column_labels=self.light_values,
            row_labels=self.exposure_values,
            image_size=(scaled_w, scaled_h),
            gap=8,
        )


@dataclass(slots=True, kw_only=True, frozen=True)
class LightExposureResults[GroundTruthT: IGroundTruth, ParamsT: IArgs, ResultT: IResult]:
    dataset: LightExposureDataset[GroundTruthT]
    result_set: ResultSet[GroundTruthT, ParamsT, ResultT]

    def grid_chart(self, *, scale: float = 1 / 6):
        chart = self.dataset.create_grid_chart(scale=scale)
        for x, light in enumerate(self.dataset.light_values):
            for y, exposure in enumerate(self.dataset.exposure_values):
                gt = self.dataset.items[(light, exposure)]
                res = self.result_set.get(gt, args=self.result_set.args_set[0])
                border_color = "#0F0" if res.score() >= 0.95 else "#F00"
                chart.add_image(res.draw(), x, y, border_size=4, border_color=border_color)

        return chart.draw()

    def __iter__(self):
        return self.result_set.__iter__()

    def __len__(self):
        return self.result_set.__len__()
