# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, override

from rich import print

from glimmer.common import colormaps, resources
from glimmer.common.math import Angle, OBBox2D, Vec2D
from glimmer.vision import Annotator, CameraPose, VisionImage
from glimmer.vision.ground_truth import (
    IInput,
    InputSet2D,
    IResult,
    ResultSet2D,
    SimpleGroundTruth,
    ground_truth_color,
    score_color,
    score_colormap,
    try_all,
)
from glimmer.vision.image import VisionImageCheckpoint

from ._test_helpers import mangle_image
from .part_detection import detect_part


def load_dataset(which: str = "parts") -> dict[str, GroundTruth]:
    root = resources.datasets_path(f"v3/bottom-camera/{which}")
    tomldata = resources.read_toml(root / "dataset.toml")
    camera_pose = CameraPose.create_from_tomldata(tomldata)

    items: dict[str, GroundTruth] = {}

    for entry in tomldata["images"]:
        # NOTE: The dataset is annotated such that the center is in absolute pixels and the rotation is CW - this is
        # because these are annotated in standard image editing software. To match our expections, we need to flip
        # handedness of the rotation.
        img = VisionImage.load(root / entry["img"], camera_pose=camera_pose)
        center = Vec2D.create(entry["center_px"])
        rotation = Angle(degrees=entry["rotation"]).flip_handedness().normalized_180()
        obb = OBBox2D(
            center=center,
            size=Vec2D.create(entry["size_px"]),
            rotation=rotation,
        )

        items[entry["img"]] = GroundTruth(
            image=img,
            expected=obb,
            part_radius=max(obb.size) / 2,
            size_mm=Vec2D.create(entry.get("size_mm", (0, 0))),
            size_name=entry.get("size_name", ""),
        )

    return items


@dataclass(frozen=True, slots=True, kw_only=True)
class GroundTruth(SimpleGroundTruth[OBBox2D]):
    size_mm: Vec2D = field(default_factory=Vec2D.zero)
    size_name: str = ""
    part_radius: float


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
class Input(IInput):
    ground_truth: GroundTruth
    kw: dict[str, Any] = field(default_factory=dict)
    mangle_kw: dict[str, Any] = field(default_factory=dict)

    @override
    def __str__(self):
        if self.mangle_kw:
            return f"{self.ground_truth} + mangle({self.mangle_kw}) + ({self.kw})"
        return f"{self.ground_truth} + ({self.kw})"


@dataclass(frozen=True, slots=True, kw_only=True)
class Result(IResult):
    passing_score: float = 0.94
    input: Input
    actual: OBBox2D
    image: VisionImage | VisionImageCheckpoint

    @property
    def expected(self) -> OBBox2D:
        # HACK: Somewhat- perhaps there's a cleaner way to do this.
        # If the image was cropped during detection, the center coordinates will be incorrect. This re-adjusts the
        # center to match the final image dimensions.
        gt = self.input.ground_truth
        expected = gt.expected
        old_center = gt.image.camera_pose.image_center
        new_center = self.image.camera_pose.image_center
        delta = new_center - old_center
        bb_center = expected.center + delta

        return OBBox2D(
            bb_center,
            expected.size,
            expected.rotation,
        )

    @override
    def score(self) -> float:
        # Returns an overall score for this result, from 0 to 1, with 1 being the best. Note that IoU is not considered
        # here, as it's not actually that important for our use case- as long as the center and the rotation are dead
        # on, it doesn't matter how well the volume overlaps.
        rotational_error_norm = abs(self.rotational_offset.degrees) / 90
        return max(0, 1.0 - self.positional_error - rotational_error_norm)

    @property
    def positional_offset(self) -> Vec2D:
        return self.actual.center - self.expected.center

    @property
    def positional_error(self) -> float:
        # Position error is based on the overall size of the item, represented as an enclosing circle. That means
        # that if the position is off by 10 units and the part's enclosing circle has a diameter of 100, the positional
        # error is 10%. Using the enclosing circle is good enough for our testing since we don't have any excessively
        # oblong parts, but a more sophisticated method would use the rotated reference's width and height.
        _, _, obb_a_radius = self.expected.enclosing_circle()
        obb_a_dia = obb_a_radius * 2 if obb_a_radius != 0 else 1
        pos_offset_magnitude = self.positional_offset.magnitude()
        return min(pos_offset_magnitude / obb_a_dia, 1)

    @property
    def rotational_offset(self) -> Angle:
        # Angle offset is tricky since the *same* OBB can be represented in multiple ways, even after normalization. There's
        # also the case where nearly square parts can cause the result's width/height to be swapped depending on which
        # dimension measures slightly larger. This approach compares the reference's angle to the result *and* to
        # a dimension-swapped result and takes the smaller of the two. This covers our test cases well.
        obb_a_theta = self.expected.rotation.normalized_90()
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
        return self.expected.intersection_over_union(self.actual)

    @override
    def draw(self):
        ann = Annotator(self.image)
        self.draw_bboxes(ann)
        ann.zoom_px(1.5)
        # self.draw_labels(ann, 5, 5)
        return ann

    def draw_bboxes(self, ann: Annotator):
        ann.draw_rotated_rect_marker(self.expected, color=ground_truth_color(), fill_alpha=0)
        ann.draw_rotated_rect_marker(self.actual, color=score_color(self), fill_alpha=0)

        max_dist = self.input.kw.get("max_distance_from_center", self.image.width)
        cx, cy = self.image.width / 2, self.image.height / 2
        ann.context.begin_path()
        ann.context.stroke_style = ann.styles.crosshair_color
        ann.context.line_width = 3
        ann.context.circle(cx, cy, max_dist)
        ann.context.stroke()

    def draw_labels(self, ann: Annotator, x: float, y: float, font_size: float = 28):
        for n, (text, color) in enumerate(
            (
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
            ann.draw_label(
                x,
                y + ((font_size + 4) * n),
                text,
                color=color,
                font=f"{font_size}px sans",
            )


def try_one(input_: Input) -> Result:
    img = input_.ground_truth.image.copy()

    if input_.mangle_kw:
        img = mangle_image(img, **input_.mangle_kw)

    result = detect_part(
        img,
        part_radius=input_.ground_truth.part_radius,
        create_annotations=True,
        **input_.kw,
    )

    result_bbox = result.image if result is not None else OBBox2D.empty()
    pp_img = img.last_checkpoint
    img.save_timeline(f"results-{img.name}")

    if result_bbox is None:
        result_bbox = OBBox2D.empty()

    result = Result(
        input=input_,
        image=pp_img,
        actual=result_bbox,
    )

    return result


def _main():
    dataset = load_dataset("parts-2")
    # if True:
    #     dataset = get_representative_data(dataset)

    args_set = {
        # "sens-0.05": dict(light_sensitivity=0.05),
        # "sens-0.1": dict(light_sensitivity=0.1),
        "sens-0.2": dict(light_sensitivity=0.5),
        # "sens-0.3": dict(light_sensitivity=0.3),
        # "sens-0.4": dict(light_sensitivity=0.4),
    }

    inputs_2d = InputSet2D.create_from(
        rows=dataset,
        columns=args_set,
        callback=lambda gt, args: Input(ground_truth=gt, kw=args),
    )

    print("rendering input.png...")
    inputs_2d.grid_chart().save("input.png")

    print("rendering histogram.png...")
    inputs_2d.histogram_grid_chart().save("histogram.png")

    print("running detection...")
    results = try_all(try_one=try_one, inputs=inputs_2d)
    results_2d = ResultSet2D.create(inputs_2d, results)

    print(results_2d.rich_score_table())

    print("rendering results.png...")
    results_2d.grid_chart(scale=1 / 2).save("results.png")

    print("done")


if __name__ == "__main__":
    _main()
