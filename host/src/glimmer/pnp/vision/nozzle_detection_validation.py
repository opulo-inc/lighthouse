# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from math import inf
from typing import Any, override

from rich import print

from glimmer.common import resources
from glimmer.common.canvas2d import IImageBitmap
from glimmer.common.math import Vec2D
from glimmer.vision import Annotator, CameraPose, Circle, CircleXYR, VisionImage
from glimmer.vision.ground_truth import (
    IResult,
    SimpleArgs,
    SimpleGroundTruth,
    ground_truth_color,
    score_color,
    try_all,
)

from ._test_helpers import mangle_image
from .nozzle_detection import NozzleTipResult, detect_nozzle


def load_dataset(nozzle_size: str) -> dict[str, GroundTruth]:
    root = resources.datasets_path(f"v3/bottom-camera/nozzles/{nozzle_size}")
    tomldata = resources.read_toml(root / "dataset.toml")
    camera_pose = CameraPose.create_from_tomldata(tomldata)

    items: dict[str, GroundTruth] = {
        entry["img"]: GroundTruth(
            image=VisionImage.load(
                root / entry["img"],
                camera_pose=camera_pose,
            ),
            expected=Circle(entry["px"]),
            expected_mm=Circle(entry["mm"]),
            circles_px=entry.get("circles_px", []),
        )
        for entry in tomldata["images"]
    }

    return items


@dataclass(frozen=True, slots=True, kw_only=True)
class GroundTruth(SimpleGroundTruth[Circle]):
    expected_mm: Circle
    circles_px: list[CircleXYR]


@dataclass(frozen=True, slots=True, kw_only=True)
class Args(SimpleArgs):
    mangle_kwargs: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True, kw_only=True)
class Result(IResult):
    passing_score: float = 0.95
    ground_truth: GroundTruth
    args: Args
    actual: NozzleTipResult | None
    image: IImageBitmap

    @override
    def score(self) -> float:
        return max(0, 1.0 - self.positional_error)

    @property
    def positional_offset_px(self) -> Vec2D:
        if not self.actual:
            return Vec2D(inf, inf)

        return self.ground_truth.expected.xy - self.actual.image.xy

    @property
    def positional_offset_mm(self) -> Vec2D:
        if not self.actual:
            return Vec2D(inf, inf)

        return self.ground_truth.expected_mm.xy - self.actual.world.xy

    @property
    def positional_error(self) -> float:
        radial_error = self.positional_offset_px.magnitude()
        d_expected = self.ground_truth.expected.r * 2
        return min(radial_error / d_expected, 1)

    @override
    def draw(self) -> Annotator:
        ann = Annotator(self.image)
        ann.draw_circle_marker_px(
            *self.ground_truth.expected,
            label=self.ground_truth.expected.label,
            color=ground_truth_color(),
            fill_alpha=0,
        )
        if self.actual:
            ann.draw_circle_marker_px(
                *self.actual.image,
                label=self.actual.image.label,
                color=score_color(self),
                fill_alpha=0,
            )
        ann.zoom_px(2)
        return ann


def try_one(ground_truth: GroundTruth, args: Args) -> Result:
    img = ground_truth.image.copy()

    if args.mangle_kwargs:
        img = mangle_image(img, **args.mangle_kwargs)

    actual = detect_nozzle(
        img,
        **args.kwargs,
    )

    return Result(
        ground_truth=ground_truth,
        args=args,
        image=img.last_annotation if img.annotations else img.last_checkpoint,
        actual=actual,
    )


def _main():
    nozzle_sizes = ("n045", "n08", "n14", "n24", "n40", "n75")
    mangle_methods = ("none", "darken", "lighten", "rescale-bright", "rescale-dark", "deep-fry")

    args_set = [
        Args(
            mangle_kwargs=dict(
                method=method,
                amount=0.5,
            )
        )
        for method in mangle_methods
    ]

    for nozzle_size in nozzle_sizes:
        print(f"testing {nozzle_size=}")
        dataset = load_dataset(nozzle_size)
        result_set = try_all(
            try_one=try_one,
            ground_truth_set=list(dataset.values()),
            args_set=args_set,
        )
        print(result_set.rich_score_table())


if __name__ == "__main__":
    _main()
