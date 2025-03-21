# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""This script is used to validate nozzle and part detection across a range of exposures."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from rich import print

from glimmer.common import resources
from glimmer.common.itertools_ext import intersperse_even
from glimmer.common.math import Angle, OBBox2D
from glimmer.vision import Annotator, CameraPose, Circle, ImageGridChart, VisionImage, filters
from glimmer.vision.ground_truth import (
    IInput,
    InputSet2D,
    IResult,
    ResultSet2D,
    try_all,
)

from . import nozzle_detection_validation, part_detection_validation


@dataclass(slots=True, kw_only=True, frozen=True)
class Input(IInput):
    ground_truth: part_detection_validation.GroundTruth | nozzle_detection_validation.GroundTruth


def load_dataset():
    root = resources.datasets_path("v3/bottom-camera/part-exposure")
    tomldata = resources.read_toml(root / "dataset.toml")
    exposure_range: list[str] = [str(x) for x in tomldata["ranges"]["exposure"][::4]]
    camera_pose = CameraPose.create_from_tomldata(tomldata)

    dataset: dict[tuple[str, str], part_detection_validation.GroundTruth | nozzle_detection_validation.GroundTruth] = {}

    # Load part detection exposure dataset, each itemset is a series of pictures of a specific part with different
    # exposures.

    for itemset_def in tomldata["itemsets"]:
        images = _load_itemset_images(root, exposure_range, camera_pose, itemset_def)
        items = {
            k: part_detection_validation.GroundTruth(
                image=image,
                expected=OBBox2D(
                    itemset_def["center_px"],
                    itemset_def["size_px"],
                    Angle(degrees=itemset_def["rotation"]),
                ),
            )
            for k, image in images.items()
        }
        dataset.update(items)

    # Also load nozzle detection exposure dataset. The exposure range and camera pose should be the same.
    root = resources.datasets_path("v3/bottom-camera/nozzle-exposure")
    tomldata = resources.read_toml(root / "dataset.toml")
    itemset_def = tomldata["items"]
    images = _load_itemset_images(root, exposure_range, camera_pose, itemset_def)
    items = {
        k: nozzle_detection_validation.GroundTruth(
            nozzle_size="n045",
            image=image,
            expected=Circle(itemset_def["expected_px"]),
            expected_mm=Circle(itemset_def["expected_mm"]),
            circles_px=[],
        )
        for k, image in images.items()
    }
    dataset.update(items)

    return dataset


def _load_itemset_images(root: Path, exposure_range: list[str], camera_pose: CameraPose, setdef: dict):
    itemset_name: str = setdef["name"]
    image_path_pattern: str = setdef["pattern"]
    image_keys_and_paths = {
        (str(exposure), itemset_name): root / image_path_pattern.format(exposure=exposure)
        for exposure in exposure_range
    }
    images = {
        k: VisionImage.load(
            path,
            camera_pose=camera_pose,
        )
        for k, path in image_keys_and_paths.items()
    }
    return images


def try_one(input_: nozzle_detection_validation.Input | part_detection_validation.Input) -> IResult:
    match input_:
        case part_detection_validation.Input():
            return part_detection_validation.try_one(input_)
        case nozzle_detection_validation.Input():
            return nozzle_detection_validation.try_one(input_)

    raise ValueError()


def input_histogram_grid_chart_with_threshold(inputs: InputSet2D):
    rows = list(intersperse_even(inputs.rows, "Histogram"))
    chart = ImageGridChart(
        rows=len(rows),
        row_labels=rows,
        columns=len(inputs.columns),
        column_labels=inputs.columns,
        cell_size=(int(1280 / 4), int(720 / 4)),
    )

    for x, y, input_ in inputs.xy_inputs():
        if not input_:
            continue
        image = input_.ground_truth.image.copy()
        filters.rescale_intensity(image)

        ann = Annotator.create(width=image.width, height=image.height)
        hist = filters.histogram(image, bins=256)
        ann.draw_histogram(hist)

        image, t = filters.threshold_distribution(image, p=0.015)

        x_t = np.interp(t, (0, 255), (0, image.width))
        ann.draw_polyline([(x_t, 0), (x_t, image.height)], stroke_color="#33FF33", thickness=10)

        chart.draw_cell(x, y * 2, image=image)
        chart.draw_cell(x, y * 2 + 1, image=ann)

    chart.draw()
    return chart.canvas


def _main():
    print("loading dataset...")

    dataset = load_dataset()
    inputs = {}

    for k, item in dataset.items():
        match item:
            case part_detection_validation.GroundTruth():
                inputs[k] = part_detection_validation.Input(
                    ground_truth=item,
                    method="contours",
                    kw=dict(
                        max_distance_from_center=max(item.expected.size) * 1.2,
                    ),
                )
            case nozzle_detection_validation.GroundTruth():
                inputs[k] = nozzle_detection_validation.Input(ground_truth=item)

    inputs_2d = InputSet2D.create(inputs)

    print("drawing inputs chart to items-inputs.png...")
    inputs_2d.grid_chart().save("items-inputs.png")

    print("drawing histogram chart to items-histograms.png...")
    input_histogram_grid_chart_with_threshold(inputs_2d).save("items-histograms.png")

    print("running detection...")
    results = try_all(
        try_one=try_one,
        inputs=inputs_2d,
    )
    results_2d = ResultSet2D.create(inputs_2d, results)

    print(results_2d)

    print("drawing results chart...")
    results_2d.grid_chart(scale=1 / 4).save("items-results.png")


if __name__ == "__main__":
    _main()
