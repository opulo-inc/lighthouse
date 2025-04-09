# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from math import inf
from pathlib import Path
from typing import Any, override

from rich import print

from glimmer.common import resources
from glimmer.common.geometry import CameraPose, CameraPosedValue, Circle, TupleXYR, Vec2D
from glimmer.vision import Annotator, VisionImage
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
from .nozzle_detection import NozzleDetectionFailure, NozzleDetectionResult, detect_nozzle

NOZZLE_SIZES = ("n045", "n08", "n14", "n24", "n40", "n75")


def load_dataset(nozzle_sizes: Sequence[str] = NOZZLE_SIZES) -> dict[str, dict[str, GroundTruth]]:
    dataset = {}

    for nozzle_size in nozzle_sizes:
        root = resources.datasets_path(f"v3/bottom-camera/nozzles/{nozzle_size}")
        tomldata = resources.read_toml(root / "dataset.toml")
        camera_pose = CameraPose.create_from_tomldata(tomldata)

        items: dict[str, GroundTruth] = {
            entry["img"]: GroundTruth.from_tomldata(
                root=root, camera_pose=camera_pose, nozzle_size=nozzle_size, data=entry
            )
            for entry in tomldata["images"]
        }

        dataset[nozzle_size] = items

    return dataset


@dataclass(frozen=True, slots=True, kw_only=True)
class GroundTruth(SimpleGroundTruth[CameraPosedValue[Circle]]):
    nozzle_size: str
    expected_mm: Circle
    circles_px: list[TupleXYR]

    @classmethod
    def from_tomldata(cls, *, root: Path, camera_pose: CameraPose, nozzle_size: str, data: Any):
        # NOTE: The dataset is annotated such that expected obb is in image space *but* the rotation is CW instead of
        # CCW- this is because these are annotated in standard image editing software. To match our expections,
        # we need to flip handedness of the rotation.
        if isinstance(data["img"], VisionImage):
            img = data["img"]
        else:
            img = VisionImage.load(root / data["img"], camera_pose=camera_pose)

        circle = Circle(data["px"])
        posed = CameraPosedValue[Circle].create_from_image_space(circle, camera_pose=camera_pose)

        return cls(
            image=img,
            nozzle_size=nozzle_size,
            expected=posed,
            expected_mm=Circle(data["mm"]),
            circles_px=data.get("circles_px", []),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class Input(IInput):
    ground_truth: GroundTruth
    kw: dict[str, Any] = field(default_factory=dict)
    mangle_kw: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True, kw_only=True)
class Result(IResult):
    passing_score: float = 0.93
    input: Input
    actual: NozzleDetectionResult | NozzleDetectionFailure
    image: VisionImage

    @property
    def expected_camera_space(self) -> Circle:
        return self.input.ground_truth.expected.camera

    @property
    def actual_camera_space(self) -> Circle | None:
        return self.actual.tip.camera if isinstance(self.actual, NozzleDetectionResult) else None

    @property
    def expected_mm(self) -> Circle:
        return self.input.ground_truth.expected_mm

    @override
    def score(self) -> float:
        return max(0, 1.0 - self.positional_error)

    @property
    def positional_offset(self) -> Vec2D:
        actual, expected = self.actual_camera_space, self.expected_camera_space
        if actual is None:
            return Vec2D(inf, inf)

        return expected.xy - actual.xy

    @property
    def positional_offset_mm(self) -> Vec2D:
        if not isinstance(self.actual, NozzleDetectionResult):
            return Vec2D(inf, inf)

        return self.expected_mm.xy - self.actual.tip.world.xy

    @property
    def positional_error(self) -> float:
        expected = self.expected_camera_space
        radial_error = self.positional_offset.magnitude()
        d_expected = expected.r * 2
        return min(radial_error / d_expected, 1)

    @property
    def positional_error_mm(self) -> float:
        radial_error = self.positional_offset_mm.magnitude()
        d_expected = self.expected_mm.r * 2
        return min(radial_error / d_expected, 1)

    @override
    def draw(self) -> Annotator:
        actual, expected = self.actual_camera_space, self.expected_camera_space

        ann = Annotator(self.image)
        ann.darken(0.6)

        ann.draw_circle_marker(
            *expected,
            space="camera",
            label="expected",
            color=ground_truth_color(),
            fill_alpha=0,
        )

        if actual is not None:
            ann.draw_circle_marker(
                *actual,
                space="camera",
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
