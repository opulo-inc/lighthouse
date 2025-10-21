# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from math import inf
from pathlib import Path
from typing import Any, ClassVar, override

from rich import print

import glimmer.vision.ground_truth as gt
from glimmer.common import resources
from glimmer.common.geometry import CameraPose, CameraPosedValue, Circle, TupleXYR, Vec2
from glimmer.vision import Annotator, VisionImage

from ._test_helpers import mangle_image
from .nozzle_detection import NozzleDetectionResult, detect_nozzle

NOZZLE_SIZES = ("n045", "n08", "n14", "n24", "n40", "n75")


def load_datasets(nozzle_sizes: Sequence[str] = NOZZLE_SIZES) -> dict[str, dict[str, GroundTruth]]:
    datasets = {}

    for nozzle_size in nozzle_sizes:
        datasets[nozzle_size] = load_dataset(nozzle_size)

    return datasets


def load_dataset(nozzle_size: str) -> dict[str, GroundTruth]:
    root = resources.datasets_path(f"v3/bottom-camera/nozzles/{nozzle_size}")
    tomldata = resources.read_toml(root / "dataset.toml")
    camera_pose = CameraPose.create_from_tomldata(tomldata)

    items: dict[str, GroundTruth] = {
        entry["img"]: GroundTruth.from_tomldata(root=root, camera_pose=camera_pose, nozzle_size=nozzle_size, data=entry)
        for entry in tomldata["images"]
    }

    return items


@dataclass(frozen=True, slots=True, kw_only=True)
class GroundTruth(gt.GroundTruth):
    value: CameraPosedValue[Circle]
    nozzle_size: str
    expected_mm: Circle
    circles_px: list[TupleXYR]

    @classmethod
    def from_tomldata(cls, *, root: Path, camera_pose: CameraPose, nozzle_size: str, data: Any):
        # NOTE: The dataset is annotated such that expected obb is in image space *but* the rotation is CW instead of
        # CCW- this is because these are annotated in standard image editing software. To match our expections,
        # we need to flip handedness of the rotation.
        img = VisionImage.load(root / data["img"], camera_pose=camera_pose)

        circle = Circle(data["px"])
        posed = CameraPosedValue[Circle].create_from_image_space(circle, camera_pose=camera_pose)

        return cls(
            image=img,
            nozzle_size=nozzle_size,
            value=posed,
            # The dataset includes additional circles detected other than just the tip.
            circles_px=data.get("circles_px", []),
            # This dataset is also annotated with expected mm size of the tip, though it's not used.
            expected_mm=Circle(data["mm"]),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class Input(gt.Input):
    ground_truth: GroundTruth
    mangle_kw: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True, kw_only=True)
class Result(gt.Result):
    passing_score: ClassVar[float] = 0.93

    input: Input
    actual: NozzleDetectionResult
    image: VisionImage

    @property
    def expected_camera_space(self) -> Circle:
        return self.expected.camera

    @property
    def actual_camera_space(self) -> Circle | None:
        return self.actual.tip.camera

    @property
    def expected_mm(self) -> Circle:
        return self.input.ground_truth.expected_mm

    @property
    @override
    def score(self) -> float:
        return max(0, 1.0 - self.positional_error)

    @property
    def positional_offset(self) -> Vec2:
        actual, expected = self.actual_camera_space, self.expected_camera_space
        if actual is None:
            return Vec2(inf, inf)

        return expected.xy - actual.xy

    @property
    def positional_offset_mm(self) -> Vec2:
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
            color=gt.ground_truth_color(),
            fill_alpha=0,
        )

        if actual is not None:
            ann.draw_circle_marker(
                *actual,
                space="camera",
                label="actual",
                color=gt.score_color(self),
                fill_alpha=0,
            )

        ann.zoom_px(2)
        return ann


def try_one(input_: Input) -> Result:
    img = input_.image.copy()

    if input_.mangle_kw:
        img = mangle_image(img, **input_.mangle_kw)

    actual = detect_nozzle(
        img,
        **input_.kwargs,
    )

    return Result(
        input=input_,
        image=img,
        actual=actual,
    )


def _main():
    datasets = load_datasets()

    inputs = {}
    for dataset_name, dataset in datasets.items():
        for n, item in enumerate(dataset.values()):
            inputs[(dataset_name, n)] = Input(ground_truth=item)

    inputs_2d = gt.InputSet2D.create(inputs=inputs)

    print("rendering input.png...")
    inputs_2d.grid_chart().save("input.png")

    print("rendering histogram.png...")
    inputs_2d.histogram_grid_chart().save("histogram.png")

    results = gt.try_all(
        try_one=try_one,
        inputs=inputs_2d,
    )

    results_2d = gt.ResultSet2D(inputs=inputs_2d, results=results)

    print(results_2d.rich_score_table())

    print("rendering to results.png....")
    results_2d.grid_chart(scale=1 / 4).save("results.png")


if __name__ == "__main__":
    _main()
