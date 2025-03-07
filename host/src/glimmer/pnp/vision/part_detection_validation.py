# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, override

from rich import print

from glimmer.common import colormaps, resources
from glimmer.common.canvas2d import IImageBitmap
from glimmer.common.math import Angle, OBBox2D, Vec2D
from glimmer.vision import Annotator, VisionImage
from glimmer.vision.ground_truth import (
    IResult,
    SimpleArgs,
    SimpleGroundTruth,
    ground_truth_color,
    score_color,
    score_colormap,
    try_all,
)

from ._test_helpers import mangle_image
from .part_detection import contours_method, keypoints_method, preprocess_image


def load_dataset() -> dict[str, GroundTruth]:
    root = resources.datasets_path("v3/bottom-camera/parts")
    tomldata = resources.read_toml(root / "dataset.toml")

    items: dict[str, GroundTruth] = {
        entry["img"]: GroundTruth(
            image=VisionImage.load(root / entry["img"]),
            expected=OBBox2D(
                center=Vec2D.create(entry["center_px"]),
                size=Vec2D.create(entry["size_px"]),
                # TODO: Flipping rotation here for now since I'm not using a real camera pose yet.
                rotation=Angle(degrees=360 - entry["rotation"]).normalized_180(),
            ),
            size_mm=Vec2D.create(entry["size_mm"]),
            size_name=entry["size_name"],
        )
        for entry in tomldata["images"]
    }
    return items


@dataclass(frozen=True, slots=True, kw_only=True)
class GroundTruth(SimpleGroundTruth[OBBox2D]):
    size_mm: Vec2D = field(default_factory=Vec2D.zero)
    size_name: str = ""


def get_representative_data(refs: dict[str, GroundTruth]) -> dict[str, GroundTruth]:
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
class Params(SimpleArgs):
    method: Literal["keypoints", "contours"]
    mangle_kwargs: dict[str, Any] = field(default_factory=dict)
    preprocess_kwargs: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True, kw_only=True)
class Result(IResult):
    passing_score: float = 0.95
    ground_truth: GroundTruth
    args: Params
    actual: OBBox2D
    image: IImageBitmap

    @override
    def score(self) -> float:
        # Returns an overall score for this result, from 0 to 1, with 1 being the best. Note that IoU is not considered
        # here, as it's not actually that important for our use case- as long as the center and the rotation are dead
        # on, it doesn't matter how well the volume overlaps.
        rotational_error_norm = abs(self.rotational_offset.degrees) / 90
        return max(0, 1.0 - self.positional_error - rotational_error_norm)

    @property
    def positional_offset(self) -> Vec2D:
        return self.actual.center - self.ground_truth.expected.center

    @property
    def positional_error(self) -> float:
        # Position error is based on the overall size of the item, represented as an enclosing circle. That means
        # that if the position is off by 10 units and the part's enclosing circle has a diameter of 100, the positional
        # error is 10%. Using the enclosing circle is good enough for our testing since we don't have any excessively
        # oblong parts, but a more sophisticated method would use the rotated reference's width and height.
        _, _, obb_a_radius = self.ground_truth.expected.enclosing_circle()
        obb_a_dia = obb_a_radius * 2 if obb_a_radius != 0 else 1
        pos_offset_magnitude = self.positional_offset.magnitude()
        return min(pos_offset_magnitude / obb_a_dia, 1)

    @property
    def rotational_offset(self) -> Angle:
        # Angle offset is tricky since the *same* OBB can be represented in multiple ways, even after normalization. There's
        # also the case where nearly square parts can cause the result's width/height to be swapped depending on which
        # dimension measures slightly larger. This approach compares the reference's angle to the result *and* to
        # a dimension-swapped result and takes the smaller of the two. This covers our test cases well.
        obb_a_theta = self.ground_truth.expected.rotation.normalized_90()
        obb_b_theta_0 = self.actual.rotation.normalized_90()
        obb_b_theta_1 = self.actual.swap_dimensions().rotation.normalized_90()
        angle_err_0 = (obb_b_theta_0 - obb_a_theta).normalized_90()
        angle_err_1 = (obb_b_theta_1 - obb_a_theta).normalized_90()
        return angle_err_0 if abs(angle_err_0) < abs(angle_err_1) else angle_err_1

    @property
    def rotational_error(self) -> float:
        return abs(self.rotational_offset.degrees) / 90

    @property
    def intersection_over_union(self) -> float:
        return self.ground_truth.expected.intersection_over_union(self.actual)

    @override
    def draw(self):
        ann = Annotator(self.image)
        self.draw_bboxes(ann)
        ann.zoom_px(2)
        self.draw_labels(ann, 5, 5)
        return ann

    def draw_bboxes(self, ann: Annotator):
        ann.draw_rotated_rect_px(self.ground_truth.expected, color=ground_truth_color(), fill_alpha=0)
        ann.draw_rotated_rect_px(self.actual, color=score_color(self), fill_alpha=0)

    def draw_labels(self, ann: Annotator, x: float, y: float, font_size: float = 28):
        for n, (text, color) in enumerate(
            (
                (
                    f"img={self.ground_truth.image.name}",
                    ann.styles.label_color,
                ),
                (
                    f"params={self.args}",
                    ann.styles.label_color,
                ),
                (
                    f"result={self.actual:0.0f}",
                    ann.styles.label_color,
                ),
                (
                    f"score={self.score() * 100:0.0f} %",
                    score_color(self),
                ),
                (
                    f"iou={self.intersection_over_union * 100:0.0f} %",
                    colormaps.normalized(score_colormap(), self.intersection_over_union, 1.0, 0.9),
                ),
                (
                    f"pos_error={self.positional_error * 100:0.0f} %",
                    colormaps.normalized(score_colormap(), self.positional_error, 0, 0.1),
                ),
                (
                    f"pos_offset={self.positional_offset:0.1f} px",
                    colormaps.normalized(score_colormap(), self.positional_error, 0, 0.1),
                ),
                (
                    f"rot_error={self.rotational_offset:0.1f~}",
                    colormaps.normalized(score_colormap(), abs(self.rotational_offset.degrees), 0, 5),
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


def try_one(ground_truth: GroundTruth, params: Params) -> Result:
    img = ground_truth.image.copy()

    if params.mangle_kwargs:
        img = mangle_image(img, **params.mangle_kwargs)

    img = preprocess_image(img, **params.preprocess_kwargs)

    method = contours_method if params.method == "contours" else keypoints_method

    result_bbox = method(
        img,
        create_annotations=True,
        **params.kwargs,
    )

    if result_bbox is None:
        result_bbox = OBBox2D.empty()

    result = Result(
        args=params,
        ground_truth=ground_truth,
        image=img.last_annotation if img.annotations else img.last_checkpoint,
        actual=result_bbox,
    )

    return result


def _main():
    ground_truths = load_dataset()
    if False:
        ground_truths = get_representative_data(ground_truths)

    params = [
        Params(method="contours", preprocess_kwargs=dict(threshold=127)),
        Params(method="keypoints", preprocess_kwargs=dict(threshold=64)),
        Params(method="contours", preprocess_kwargs=dict(threshold=64)),
        # Params(mangle_kwargs=dict(method="darken", amount=0.2), method="contours"),
        # Params(mangle_kwargs=dict(method="lighten", amount=0.2), method="contours"),
    ]

    ground_truths_values = list(ground_truths.values())

    result_set = try_all(try_one=try_one, ground_truth_set=ground_truths_values, args_set=params)

    print(result_set.rich_score_table())

    result_set.grid_chart().save("output.png")

    print("done")


if __name__ == "__main__":
    _main()
