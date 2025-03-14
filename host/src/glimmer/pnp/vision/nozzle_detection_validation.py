# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from math import inf
from typing import Any, override

from rich import print

from glimmer.common import resources
from glimmer.common.math import Vec2D
from glimmer.vision import Annotator, CameraPose, Circle, CircleXYR, VisionImage
from glimmer.vision.ground_truth import (
    IInput,
    InputSet2D,
    IResult,
    ResultSet2D,
    SimpleGroundTruth,
    ground_truth_color,
    score_color,
    try_all,
)

from ._test_helpers import mangle_image
from .nozzle_detection import NozzleTipResult, detect_nozzle

NOZZLE_SIZES = ("n045", "n08", "n14", "n24", "n40", "n75")


def load_dataset(nozzle_sizes: Sequence[str] = NOZZLE_SIZES) -> dict[str, dict[str, GroundTruth]]:
    dataset = {}

    for nozzle_size in nozzle_sizes:
        root = resources.datasets_path(f"v3/bottom-camera/nozzles/{nozzle_size}")
        tomldata = resources.read_toml(root / "dataset.toml")
        camera_pose = CameraPose.create_from_tomldata(tomldata)

        items: dict[str, GroundTruth] = {
            entry["img"]: GroundTruth(
                image=VisionImage.load(
                    root / entry["img"],
                    camera_pose=camera_pose,
                ),
                nozzle_size=nozzle_size,
                expected=Circle(entry["px"]),
                expected_mm=Circle(entry["mm"]),
                circles_px=entry.get("circles_px", []),
            )
            for entry in tomldata["images"]
        }

        dataset[nozzle_size] = items

    return dataset


@dataclass(frozen=True, slots=True, kw_only=True)
class GroundTruth(SimpleGroundTruth[Circle]):
    nozzle_size: str
    expected_mm: Circle
    circles_px: list[CircleXYR]


@dataclass(frozen=True, slots=True, kw_only=True)
class Input(IInput):
    ground_truth: GroundTruth
    kw: dict[str, Any] = field(default_factory=dict)
    mangle_kw: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True, kw_only=True)
class Result(IResult):
    passing_score: float = 0.93
    input: Input
    actual: NozzleTipResult | None
    image: VisionImage

    @property
    def expected_px(self) -> Circle:
        # If the image was cropped during detection, the center coordinates will be incorrect. This re-adjusts the
        # center to match the final image dimensions.
        gt = self.input.ground_truth
        expected = gt.expected
        old_center = gt.image.camera_pose.image_center
        new_center = self.image.camera_pose.image_center
        delta = new_center - old_center
        adjusted_center = expected.xy + delta

        return Circle((*adjusted_center, expected.r))

    @property
    def expected_mm(self) -> Circle:
        return self.input.ground_truth.expected_mm

    @override
    def score(self) -> float:
        return max(0, 1.0 - self.positional_error_px)

    @property
    def positional_offset_px(self) -> Vec2D:
        if not self.actual:
            return Vec2D(inf, inf)

        return self.expected_px.xy - self.actual.image.xy

    @property
    def positional_offset_mm(self) -> Vec2D:
        if not self.actual:
            return Vec2D(inf, inf)

        return self.expected_mm.xy - self.actual.world.xy

    @property
    def positional_error_px(self) -> float:
        radial_error = self.positional_offset_px.magnitude()
        d_expected = self.expected_px.r * 2
        return min(radial_error / d_expected, 1)

    @property
    def positional_error_mm(self) -> float:
        radial_error = self.positional_offset_mm.magnitude()
        d_expected = self.expected_mm.r * 2
        return min(radial_error / d_expected, 1)

    @override
    def draw(self) -> Annotator:
        ann = Annotator(self.image)
        ann.darken(0.6)
        ann.draw_circle_marker_px(
            *self.expected_px,
            label="expected",
            color=ground_truth_color(),
            fill_alpha=0,
        )

        if self.actual:
            ann.draw_circle_marker_px(
                *self.actual.image,
                label="actual",
                color=score_color(self),
                fill_alpha=0,
            )
        ann.zoom_px(2)
        return ann


def try_one(input_: Input) -> Result:
    img = input_.ground_truth.image.copy()

    if input_.mangle_kw:
        img = mangle_image(img, **input_.mangle_kw)

    actual = detect_nozzle(
        img,
        **input_.kw,
    )

    return Result(
        input=input_,
        image=img,
        actual=actual,
    )


def _main():
    dataset = load_dataset()

    first_dataset = next(iter(dataset.values()))
    rows = {str(x): x for x in range(len(first_dataset))}

    inputs_2d: InputSet2D[Input] = InputSet2D.create_from(
        rows=rows,
        columns=dataset,
        callback=lambda n, ds: Input(ground_truth=list(ds.values())[n]),
    )

    print("rendering input.png...")
    inputs_2d.grid_chart().save("input.png")

    print("rendering histogram.png...")
    inputs_2d.histogram_grid_chart().save("histogram.png")

    results = try_all(
        try_one=try_one,
        inputs=inputs_2d,
    )
    results_2d = ResultSet2D.create(inputs_2d, results)

    print(results_2d.rich_score_table())

    print("rendering to results.png....")
    results_2d.grid_chart(scale=1 / 4).save("results.png")


if __name__ == "__main__":
    _main()
