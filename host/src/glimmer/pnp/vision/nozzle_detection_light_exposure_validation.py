# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

import itertools

from rich import print

from glimmer.common import resources
from glimmer.vision import CameraPose, Circle, VisionImage
from glimmer.vision.ground_truth import try_all

from .ground_truth_light_exposure import LightExposureDataset, LightExposureResults
from .nozzle_detection_validation import Args, GroundTruth, try_one


def load_dataset() -> LightExposureDataset[GroundTruth]:
    root = resources.datasets_path("v3/bottom-camera/nozzle-light-and-exposure")
    tomldata = resources.read_toml(root / "dataset.toml")

    exposure_range: list[int] = tomldata["ranges"]["exposure"]
    light_range: list[int] = tomldata["ranges"]["light"]
    image_path_pattern: str = tomldata["images"]["pattern"]
    camera = CameraPose.create_from_tomldata(tomldata)
    circle_px = Circle(tomldata["reference"]["px"])
    circle_mm = Circle(tomldata["reference"]["mm"])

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
            expected=circle_px,
            expected_mm=circle_mm,
            circles_px=[],
        )
        for (k, path) in image_keys_and_paths.items()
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

    print("drawing inputs chart to nozzle-inputs.png...")
    dataset.grid_chart().save("nozzle-inputs.png")

    print("drawing histogram chart to nozzle-histograms.png...")
    dataset.histogram_grid_chart().save("nozzle-histograms.png")

    print("running detection...")

    params = Args()
    results_set = try_all(try_one=try_one, ground_truth_set=dataset.ground_truth_set(), args_set=[params])
    results = LightExposureResults(dataset=dataset, result_set=results_set)

    print("drawing results chart to nozzle-results.png...")
    results.grid_chart().save("nozzle-results.png")

    num_passed = len([result.score for result in results if result.score() >= 0.95])
    print(f"overall: {num_passed} / {len(results)}")


if __name__ == "__main__":
    _main()
