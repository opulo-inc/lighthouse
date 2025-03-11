# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""This script is used to validate nozzle and part detection across a range of exposures."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from rich import print

from glimmer.common import resources
from glimmer.common.math.angle import Angle
from glimmer.common.math.obbox2d import OBBox2D
from glimmer.vision import Circle, VisionImage
from glimmer.vision.camera_pose import CameraPose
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


def _main():
    print("loading dataset...")

    dataset = load_dataset()
    inputs = {}
    for k, item in dataset.items():
        match item:
            case part_detection_validation.GroundTruth():
                inputs[k] = part_detection_validation.Input(ground_truth=item, method="contours")
            case nozzle_detection_validation.GroundTruth():
                inputs[k] = nozzle_detection_validation.Input(ground_truth=item)

    inputs_2d = InputSet2D.create(inputs)

    print("drawing inputs chart to items-inputs.png...")
    inputs_2d.grid_chart().save("items-inputs.png")

    print("drawing histogram chart to items-histograms.png...")
    inputs_2d.histogram_grid_chart().save("items-histograms.png")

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
