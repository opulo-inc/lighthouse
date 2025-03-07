# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

import itertools

from rich import print

from glimmer.common import resources
from glimmer.common.math import Angle, OBBox2D
from glimmer.vision import CameraPose, VisionImage

from .ground_truth_light_exposure import LightExposureDataset, LightExposureResults
from .part_detection_validation import (
    GroundTruth,
    Params,
    try_all,
    try_one,
)


def load_dataset() -> LightExposureDataset[GroundTruth]:
    root = resources.datasets_path("v3/bottom-camera/part-light-and-exposure")
    tomldata = resources.read_toml(root / "dataset.toml")

    exposure_range: list[int] = tomldata["ranges"]["exposure"]
    light_range: list[int] = tomldata["ranges"]["light"]
    image_path_pattern: str = tomldata["images"]["pattern"]
    camera = CameraPose.create_from_tomldata(tomldata)
    obb = OBBox2D(
        tomldata["reference"]["center_px"],
        tomldata["reference"]["size_px"],
        Angle(degrees=360 - tomldata["reference"]["angle"]).normalized_180(),
    )

    image_keys_and_paths = {
        (light, exposure): root / image_path_pattern.format(light=light, exposure=exposure)
        for light, exposure in itertools.product(light_range, exposure_range)
    }

    items = {
        k: GroundTruth(
            image=VisionImage.load(
                path,
                camera_pose=camera,
            ),
            expected=obb,
        )
        for k, path in image_keys_and_paths.items()
    }

    dataset = LightExposureDataset(
        camera=camera,
        exposure_values=exposure_range,
        light_values=light_range,
        items=items,
    )
    return dataset


def _main():
    print("loading dataset...")
    dataset = load_dataset()

    print("drawing inputs chart to part-inputs.png...")
    dataset.grid_chart().save("part-inputs.png")

    print("drawing histogram chart to part-histograms.png...")
    dataset.histogram_grid_chart().save("part-histograms.png")

    print("running detection...")

    params = Params(
        method="contours",
        preprocess_kwargs=dict(
            threshold=127,
        ),
        kwargs=dict(
            max_distance_from_center=60,
        ),
    )

    result_set = try_all(try_one=try_one, ground_truth_set=dataset.ground_truth_set(), args_set=[params])
    results = LightExposureResults(dataset=dataset, result_set=result_set)

    print("drawing results chart to part-results.png...")
    results.grid_chart().save("part-results.png")

    num_passed = len([result.score for result in results if result.score() >= 0.95])
    print(f"overall: {num_passed} / {len(results)}")


if __name__ == "__main__":
    _main()
