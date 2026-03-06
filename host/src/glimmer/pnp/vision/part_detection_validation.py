# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from math import inf
from pathlib import Path
from typing import Any, ClassVar, override

from rich import print

import glimmer.vision.ground_truth as gt
from glimmer.common import colormaps, resources
from glimmer.common.geometry import Angle, CameraPose, CameraPosedValue, OBBox2, Vec2
from glimmer.vision import Annotator, Checkpoint, VisionImage

from ._test_helpers import mangle_image
from .part_detection import PartDetectionResult, detect_part


def load_dataset(which: str = "parts") -> dict[str, GroundTruth]:
    root = resources.datasets_path(f"v3/bottom-camera/{which}")
    tomldata = resources.read_toml(root / "dataset.toml")
    camera_pose = CameraPose.create_from_tomldata(tomldata)

    items: dict[str, GroundTruth] = {}

    for entry in tomldata["images"]:
        items[entry["img"]] = GroundTruth.from_tomldata(data=entry, camera_pose=camera_pose, root=root)

    return items


@dataclass(frozen=True, slots=True, kw_only=True)
class GroundTruth(gt.GroundTruth):
    value: CameraPosedValue[OBBox2]
    size_mm: Vec2 = Vec2()
    size_name: str = ""
    part_diameter_px: float

    @classmethod
    def from_tomldata(cls, *, root: Path, camera_pose: CameraPose, data: Any):
        # NOTE: The dataset is annotated such that expected obb is in image space *but* the rotation is CW instead of
        # CCW- this is because these are annotated in standard image editing software. To match our expections,
        # we need to flip handedness of the rotation.

        img = data.get("img")
        if isinstance(img, str):
            img = VisionImage.load(
                root / data["img"],
                camera_pose=camera_pose,
            )

        center = Vec2(data["center_px"])
        size = Vec2(data["size_px"])
        rotation = Angle(degrees=data["rotation"]).flip().normalize_180()

        obb = OBBox2(
            center=center,
            size=size,
            rotation=rotation,
        )

        posed_obb = CameraPosedValue.create_from_image_space(obb, camera_pose=camera_pose)

        return cls(
            image=img,
            value=posed_obb,
            part_diameter_px=max(obb.size),
            size_mm=Vec2(data.get("size_mm", (0, 0))),
            size_name=data.get("size_name", ""),
        )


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
class Input(gt.Input):
    ground_truth: GroundTruth
    mangle_kw: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True, kw_only=True)
class Result(gt.Result):
    passing_score: ClassVar[float] = 0.97

    input: Input
    actual: PartDetectionResult
    image: VisionImage | Checkpoint

    @property
    def expected_camera_space(self) -> OBBox2:
        return self.ground_truth.value.camera

    @property
    def actual_camera_space(self) -> OBBox2 | None:
        return self.actual.obb.camera

    @property
    @override
    def score(self) -> float:
        # Returns an overall score for this result, from 0 to 1, with 1 being the best. Note that IoU is not considered
        # here, as it's not actually that important for our use case- as long as the center and the rotation are dead
        # on, it doesn't matter how well the volume overlaps.
        rotational_error_norm = abs(self.rotational_offset.degrees) / 90
        return max(0, 1.0 - self.positional_error - rotational_error_norm)

    @property
    def positional_offset(self) -> Vec2:
        if self.actual_camera_space is None:
            return Vec2(inf, inf)
        return self.actual_camera_space.center - self.expected_camera_space.center

    @property
    def positional_error(self) -> float:
        # Position error is based on the overall size of the item, represented as an enclosing circle. That means
        # that if the position is off by 10 units and the part's enclosing circle has a diameter of 100, the positional
        # error is 10%. Using the enclosing circle is good enough for our testing since we don't have any excessively
        # oblong parts, but a more sophisticated method would use the rotated reference's width and height.
        expected = self.expected_camera_space
        _, _, obb_a_radius = expected.enclosing_circle
        obb_a_dia = obb_a_radius * 2 if obb_a_radius != 0 else 1
        pos_offset_magnitude = self.positional_offset.magnitude()
        return min(pos_offset_magnitude / obb_a_dia, 1)

    @property
    def rotational_offset(self) -> Angle:
        actual, expected = self.actual_camera_space, self.expected_camera_space
        if actual is None:
            return Angle(degrees=inf)

        # Angle offset is tricky since the *same* OBB can be represented in multiple ways, even after normalization. There's
        # also the case where nearly square parts can cause the result's width/height to be swapped depending on which
        # dimension measures slightly larger. This approach compares the reference's angle to the result *and* to
        # a dimension-swapped result and takes the smaller of the two. This covers our test cases well.
        obb_a_theta = expected.rotation.normalize_90()
        obb_b_theta_0 = actual.rotation.normalize_90()
        obb_b_theta_1 = actual.swap_dimensions().rotation.normalize_90()
        angle_err_0 = (obb_b_theta_0 - obb_a_theta).normalize_90()
        angle_err_1 = (obb_b_theta_1 - obb_a_theta).normalize_90()
        return angle_err_0 if abs(angle_err_0) < abs(angle_err_1) else angle_err_1

    @property
    def rotational_error(self) -> float:
        return abs(self.rotational_offset.degrees) / 90

    @property
    def intersection_over_union(self) -> float:
        actual, expected = self.actual_camera_space, self.expected_camera_space
        if actual is None:
            return 0
        return expected.intersection_over_union(actual)

    @override
    def draw(self):
        ann = Annotator(self.image)
        self.draw_bboxes(ann)
        ann.zoom_px(1.5)
        # self.draw_labels(ann, 5, 5)
        return ann

    def draw_bboxes(self, ann: Annotator):
        actual, expected = self.actual_camera_space, self.expected_camera_space

        ann.draw_rotated_rect_marker(
            expected,
            space="camera",
            color=gt.ground_truth_color(),
            fill_alpha=0,
            thickness=1,
        )

        if actual is not None:
            ann.draw_rotated_rect_marker(
                actual,
                space="camera",
                color=gt.score_color(self),
                fill_alpha=0,
                thickness=1,
            )

        part_radius = self.input.ground_truth.part_diameter_px / 2
        cx, cy = self.image.width / 2, self.image.height / 2
        ann.drawing.draw_circle(
            cx,
            cy,
            part_radius,
            stroke_color=ann.styles.crosshair_color,
            thickness=2,
        )

    def draw_labels(self, ann: Annotator, x: float, y: float, font_size: float = 28):
        for n, (text, color) in enumerate(
            (
                (
                    f"result={self.actual:0.0f}",
                    ann.styles.label_color,
                ),
                (
                    f"score={self.score * 100:0.0f} %",
                    gt.score_color(self),
                ),
                (
                    f"iou={self.intersection_over_union * 100:0.0f} %",
                    colormaps.normalized(gt.score_colormap(), self.intersection_over_union, 1.0, 0.9),
                ),
                (
                    f"pos_error={self.positional_error * 100:0.0f} %",
                    colormaps.normalized(gt.score_colormap(), self.positional_error, 0, 0.1),
                ),
                (
                    f"pos_offset={self.positional_offset:0.1f} px",
                    colormaps.normalized(gt.score_colormap(), self.positional_error, 0, 0.1),
                ),
                (
                    f"rot_error={self.rotational_offset:0.1f~}",
                    colormaps.normalized(gt.score_colormap(), abs(self.rotational_offset.degrees), 0, 5),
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


def try_one(input_: Input, *, save_timeline: bool = True) -> Result:
    img = input_.ground_truth.image.copy()

    if input_.mangle_kw:
        img = mangle_image(img, **input_.mangle_kw)

    diameter_mm = img.camera_pose.px_to_mm(input_.ground_truth.part_diameter_px)

    result = detect_part(
        img,
        part_diameter_mm=diameter_mm,
        **input_.kwargs,
    )

    pp_img = img.timeline.end() or img

    if save_timeline:
        result.save_chart(f"results-{img.name}")

    result = Result(
        input=input_,
        image=pp_img,
        actual=result,
    )

    return result


def _main():
    dataset = load_dataset("parts")
    # if True:
    #     dataset = get_representative_data(dataset)

    variants = {
        "defaults": dict(),
    }

    inputs = {}
    for variant_name, variant in variants.items():
        for name, ground_truth in dataset.items():
            inputs[(variant_name, name)] = Input(ground_truth=ground_truth, kwargs=variant)

    inputs_2d = gt.InputSet2D.create(inputs)

    print("rendering input.png...")
    inputs_2d.grid_chart().save("input.png")

    print("rendering histogram.png...")
    inputs_2d.histogram_grid_chart().save("histogram.png")

    print("running detection...")
    results = gt.try_all(try_one=try_one, inputs=inputs_2d)
    results_2d = gt.ResultSet2D(inputs=inputs_2d, results=results)

    print(results_2d.rich_score_table())

    print("rendering results.png...")
    results_2d.grid_chart(scale=1 / 2).save("results.png")

    print("done")


if __name__ == "__main__":
    _main()
