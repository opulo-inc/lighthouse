# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, ClassVar, Literal, override

import numpy as np
import rich.table
from rich import print

from glimmer.common import colormaps, resources
from glimmer.common.canvas2d import Color, IImageBitmap
from glimmer.common.math import Angle, OBBox2D, Vec2D
from glimmer.pnp.vision._test_helpers import mangle_image
from glimmer.vision import Annotator, VisionImage
from glimmer.vision.image_grid_chart import ImageGridChart

from .part_detection import contours_method, keypoints_method, preprocess_image


@dataclass(slots=True)
class PartDetectionReferenceData:
    n: int
    img_name: str
    img: VisionImage
    obb_px: OBBox2D
    size_mm: Vec2D = field(default_factory=Vec2D.zero)
    size_name: str = ""


def load_reference_data() -> dict[str, PartDetectionReferenceData]:
    root = "v3/bottom-camera/parts"
    tomldata = resources.read_toml(f"{root}/dataset.toml")

    items: dict[str, PartDetectionReferenceData] = {
        entry["img"]: PartDetectionReferenceData(
            n=n,
            img_name=entry["img"],
            img=VisionImage.load(resources.path(f"{root}/{entry['img']}")),
            obb_px=OBBox2D(
                center=Vec2D.create(entry["center_px"]),
                size=Vec2D.create(entry["size_px"]),
                # TODO: Flipping rotation here for now since I'm not using a real camera pose yet.
                rotation=Angle(degrees=360 - entry["rotation"]).normalized_180(),
            ),
            size_mm=Vec2D.create(entry["size_mm"]),
            size_name=entry["size_name"],
        )
        for n, entry in enumerate(tomldata["images"])
    }
    return items


def get_representative_data(refs: dict[str, PartDetectionReferenceData]) -> dict[str, PartDetectionReferenceData]:
    rep_set = (
        "cap-4.png",
        "cap-5.png",
        "cap-9.png",
        "alum-1.png",
        "inductor-1.png",
        "qfp-48-1.png",
        "sod-123-3.png",
        "soic-8-1.png",
        "sot-23-2.png",
        "sot-223-1.png",
        "wson-8-1.png",
        "xtal-1.png",
    )
    return {k: refs[k] for k in rep_set}


@dataclass(frozen=True, slots=True, kw_only=True)
class PartDetectionRunParams:
    method: Literal["keypoints", "contours"]
    mangle_kwargs: dict[str, Any] = field(default_factory=dict)
    preprocess_kwargs: dict[str, Any] = field(default_factory=dict)
    method_kwargs: dict[str, Any] = field(default_factory=dict)

    @property
    def name(self) -> str:
        mangle_kw = ",".join(f"{k}={v}" for k, v in self.mangle_kwargs.items())
        prep_kw = ",".join(f"{k}={v}" for k, v in self.preprocess_kwargs.items())
        meth_kw = ",".join(f"{k}={v}" for k, v in self.method_kwargs.items())

        if mangle_kw:
            mangle_kw = f"mangle({mangle_kw})+"
        if prep_kw:
            prep_kw = f"prep({prep_kw})+"

        return f"{mangle_kw}{prep_kw}{self.method}({meth_kw})"

    @override
    def __str__(self) -> str:
        return self.name


@dataclass(frozen=True, slots=True, kw_only=True)
class PartDetectionRunResult:
    REFERENCE_COLOR: ClassVar[str] = "#FF0000"
    COLORMAP: ClassVar = colormaps.isoluminant_blue_pink()

    params: PartDetectionRunParams
    reference: PartDetectionReferenceData
    result_img: IImageBitmap
    result_bbox: OBBox2D

    @property
    def reference_bbox(self):
        return self.reference.obb_px

    @property
    def score(self):
        # Returns an overall score for this result, from 0 to 1, with 1 being the best. Note that IoU is not considered
        # here, as it's not actually that important for our use case- as long as the center and the rotation are dead
        # on, it doesn't matter how well the volume overlaps.
        rotational_error_norm = abs(self.rotational_offset.degrees) / 90
        return max(0, 1.0 - self.positional_error - rotational_error_norm)

    @property
    def positional_offset(self) -> Vec2D:
        return self.result_bbox.center - self.reference_bbox.center

    @property
    def positional_error(self) -> float:
        # Position error is based on the overall size of the item, represented as an enclosing circle. That means
        # that if the position is off by 10 units and the part's enclosing circle has a diameter of 100, the positional
        # error is 10%. Using the enclosing circle is good enough for our testing since we don't have any excessively
        # oblong parts, but a more sophisticated method would use the rotated reference's width and height.
        _, _, obb_a_radius = self.reference_bbox.enclosing_circle()
        obb_a_dia = obb_a_radius * 2 if obb_a_radius != 0 else 1
        pos_offset_magnitude = self.positional_offset.magnitude()
        return min(pos_offset_magnitude / obb_a_dia, 1)

    @property
    def rotational_offset(self) -> Angle:
        # Angle offset is tricky since the *same* OBB can be represented in multiple ways, even after normalization. There's
        # also the case where nearly square parts can cause the result's width/height to be swapped depending on which
        # dimension measures slightly larger. This approach compares the reference's angle to the result *and* to
        # a dimension-swapped result and takes the smaller of the two. This covers our test cases well.
        obb_a_theta = self.reference_bbox.rotation.normalized_90()
        obb_b_theta_0 = self.result_bbox.rotation.normalized_90()
        obb_b_theta_1 = self.result_bbox.swap_dimensions().rotation.normalized_90()
        angle_err_0 = (obb_b_theta_0 - obb_a_theta).normalized_90()
        angle_err_1 = (obb_b_theta_1 - obb_a_theta).normalized_90()
        return angle_err_0 if abs(angle_err_0) < abs(angle_err_1) else angle_err_1

    @property
    def rotational_error(self) -> float:
        return abs(self.rotational_offset.degrees) / 90

    @property
    def intersection_over_union(self) -> float:
        return self.reference_bbox.intersection_over_union(self.result_bbox)

    def draw(self):
        ann = Annotator(self.result_img)
        self.draw_bboxes(ann)
        ann.zoom_px(2)
        self.draw_labels(ann, 5, 5)
        return ann

    def draw_bboxes(self, ann: Annotator):
        ann.draw_rotated_rect_px(self.reference_bbox, color=self.REFERENCE_COLOR, fill_alpha=0)
        ann.draw_rotated_rect_px(self.result_bbox, color=self._color_for_value(self.score, 1.0, 0.8), fill_alpha=0)

    def draw_labels(self, ann: Annotator, x: float, y: float, font_size: float = 28):
        for n, (text, color) in enumerate(
            (
                (
                    f"img={self.reference.img_name}",
                    ann.styles.label_color,
                ),
                (
                    f"params={self.params}",
                    ann.styles.label_color,
                ),
                (
                    f"result={self.result_bbox:0.0f}",
                    ann.styles.label_color,
                ),
                (
                    f"score={self.score * 100:0.0f} %",
                    self._color_for_value(self.score, 1.0, 0.8),
                ),
                (
                    f"iou={self.intersection_over_union * 100:0.0f} %",
                    self._color_for_value(self.intersection_over_union, 1.0, 0.9),
                ),
                (
                    f"pos_error={self.positional_error * 100:0.0f} %",
                    self._color_for_value(self.positional_error, 0, 0.1),
                ),
                (
                    f"pos_offset={self.positional_offset:0.1f} px",
                    self._color_for_value(self.positional_error, 0, 0.1),
                ),
                (
                    f"rot_error={self.rotational_offset:0.1f~}",
                    self._color_for_value(abs(self.rotational_offset.degrees), 0, 5),
                ),
            )
        ):
            ann.draw_label_px(
                x,
                y + ((font_size + 4) * n),
                text,
                color=color,
                font=f"{font_size}px sans",
            )

    def __rich_repr__(self):
        yield "img", self.reference.img_name
        yield "params", self.params
        yield "result", self.result_bbox
        yield "score", self.score
        yield "intersection_over_union", self.intersection_over_union
        yield "positional_error", self.positional_error
        yield "positional_offset", self.positional_offset
        yield "rotational_error", self.rotational_error
        yield "rotational_offset", self.rotational_offset

    def _color_for_value(self, val: float, vmin: float, vmax: float) -> Color:
        return colormaps.normalized(self.COLORMAP, val=val, vmin=vmin, vmax=vmax, clip=True)


def run_one(item: PartDetectionReferenceData, params: PartDetectionRunParams) -> PartDetectionRunResult:
    img = item.img.copy()

    if params.mangle_kwargs:
        img = mangle_image(img, **params.mangle_kwargs)

    img = preprocess_image(img, **params.preprocess_kwargs)

    method = contours_method if params.method == "contours" else keypoints_method

    result_bbox = method(img, create_annotations=True, **params.method_kwargs)

    if result_bbox is None:
        result_bbox = OBBox2D.empty()

    result = PartDetectionRunResult(
        params=params,
        reference=item,
        result_img=img.last_annotation if img.annotations else img.last_checkpoint,
        result_bbox=result_bbox,
    )

    return result


def print_results_table(
    *,
    references: list[PartDetectionReferenceData],
    run_params: list[PartDetectionRunParams],
    run_results: dict[tuple[int, int], PartDetectionRunResult],
):
    def format_score(score):
        color = colormaps.normalized(
            colormaps.isoluminant_blue_pink(), val=score, vmin=0.9, vmax=1.0, clip=True, reverse=True
        )
        return f"[{color}]{score * 100:0.0f}[/]"

    scores = np.array([result.score for result in run_results.values()])
    scores = scores.reshape((-1, len(run_params)))
    average_scores = np.mean(scores, axis=0)

    table = rich.table.Table()
    table.add_column("input", overflow="fold")

    for params in run_params:
        table.add_column(f"{params}".replace("+", "\n+"), justify="right")

    for ref, row in zip(references, scores, strict=True):
        table.add_row(
            ref.img_name,
            *(format_score(score) for score in row),
        )

    table.add_row(end_section=True)

    table.add_row("[bold]average[/]", *(format_score(score) for score in average_scores))

    print(table)


def save_results_chart(
    *,
    references: list[PartDetectionReferenceData],
    run_params: list[PartDetectionRunParams],
    run_results: dict[tuple[int, int], PartDetectionRunResult],
):
    print("creating results chart ...")

    chart = ImageGridChart(
        column_labels=["input", *[p.name for p in run_params]],
        row_labels=[i.img_name for i in references],
        image_size=(1280 / 4, 720 / 4),
        label_size=100,
        gap=6,
    )

    for n, ref in enumerate(references):
        chart.add_image(ref.img, 0, n)
        for m, _ in enumerate(run_params):
            result = run_results[(n, m)]
            border_color = "#0F0" if result.score >= 0.95 else "#F00"
            chart.add_image(result.draw(), m + 1, n, border_color=border_color, border_size=3)

    chart.draw().save("output.png")


def _main():
    ref_data = load_reference_data()
    if False:
        ref_data = get_representative_data(ref_data)

    run_params = [
        PartDetectionRunParams(method="keypoints", preprocess_kwargs=dict(threshold=64)),
        PartDetectionRunParams(method="contours", preprocess_kwargs=dict(threshold=64)),
        PartDetectionRunParams(method="contours", preprocess_kwargs=dict(threshold=127)),
        PartDetectionRunParams(mangle_kwargs=dict(method="darken", amount=0.2), method="contours"),
        PartDetectionRunParams(mangle_kwargs=dict(method="lighten", amount=0.2), method="contours"),
    ]

    run_results: dict[tuple[int, int], PartDetectionRunResult] = {}

    for n, item in enumerate(ref_data.values()):
        print(f"processing ({n + 1} / {len(ref_data)})...")
        for m, params in enumerate(run_params):
            print(f"* using {params}...")
            result = run_one(item, params)
            run_results[(n, m)] = result

    print_results_table(
        references=list(ref_data.values()),
        run_params=run_params,
        run_results=run_results,
    )

    save_results_chart(
        references=list(ref_data.values()),
        run_params=run_params,
        run_results=run_results,
    )

    print("done")


if __name__ == "__main__":
    _main()
