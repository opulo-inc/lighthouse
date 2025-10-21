# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from math import inf
from pathlib import Path
from typing import Any, ClassVar, override

from rich import print

import glimmer.vision.ground_truth as gt
from glimmer.common import resources
from glimmer.common.geometry import CameraPose, Circle
from glimmer.common.geometry.camera_pose import CameraPosedValue
from glimmer.common.geometry.vec2 import Vec2
from glimmer.pnp.errors import DetectionError
from glimmer.vision import Annotator, VisionImage
from glimmer.vision.timeline import Checkpoint

from .fiducial_detection import FiducialDetectionResult, detect_fiducials


def load_dataset(which: str) -> dict[str, GroundTruth]:
    root = resources.datasets_path(which)
    tomldata = resources.read_toml(root / "dataset.toml")
    camera_pose = CameraPose.create_from_tomldata(tomldata)

    items: dict[str, GroundTruth] = {}

    for entry in tomldata["images"]:
        items[entry["img"]] = GroundTruth.from_tomldata(
            data=entry,
            camera_pose=camera_pose,
            root=root,
        )

    return items


@dataclass(frozen=True, slots=True, kw_only=True)
class GroundTruth(gt.GroundTruth):
    @classmethod
    def from_tomldata(cls, *, root: Path, camera_pose: CameraPose, data: Any):
        img = VisionImage.load(root / data["img"], camera_pose=camera_pose)

        circle = Circle(data["px"])
        posed_circle = CameraPosedValue.create_from_image_space(
            circle,
            camera_pose=camera_pose,
        )

        return cls(
            image=img,
            value=posed_circle,
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class Result(gt.Result):
    passing_score: ClassVar[float] = 0.9

    input: gt.Input
    actual: FiducialDetectionResult
    image: VisionImage | Checkpoint

    @property
    @override
    def score(self) -> float:
        return max(0, 1.0 - self.positional_error)

    @property
    def expected_camera_space(self) -> Circle:
        return self.expected.camera

    @property
    def actual_camera_space(self) -> Circle | None:
        if isinstance(self.actual, DetectionError):
            return None
        return self.actual.fiducials[0].camera

    @property
    def positional_offset(self) -> Vec2:
        expected = self.expected_camera_space
        actual = self.actual_camera_space

        if actual is None:
            return Vec2(inf, inf)

        return expected.center - actual.center

    @property
    def positional_error(self) -> float:
        return self.positional_offset.magnitude() / self.expected.camera.radius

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


def try_one(input_: gt.Input) -> Result | gt.FailedResult:
    img = input_.ground_truth.image.copy()

    try:
        actual = detect_fiducials(
            img,
            **input_.kwargs,
        )
        result = Result(
            input=input_,
            image=img,
            actual=actual,
        )

    except DetectionError as err:
        result = gt.FailedResult(
            input=input_,
            error=err,
        )

    return result


def _main():
    dataset = load_dataset("v3/top-camera/homing-fiducial/sweep-x")
    # dataset = load_dataset("v3/top-camera/homing-fiducial/sweep-exposure")

    variants = {
        "defaults": dict(),
    }

    inputs = {}
    for variant_name, variant in variants.items():
        for name, ground_truth in dataset.items():
            inputs[(variant_name, name)] = gt.Input(ground_truth=ground_truth, kwargs=variant)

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
