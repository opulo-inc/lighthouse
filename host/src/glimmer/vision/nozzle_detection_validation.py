# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal

import numpy as np
import rich

from glimmer.common import resources
from glimmer.common.math import Vec2D
from glimmer.vision.annotation import Annotator
from glimmer.vision.filters import adjust_gamma, rescale_intensity

from .camera_transform import CameraTransform, HomologousValues
from .circles import Circle, CircleXYR
from .image import VisionImage
from .nozzle_detection import NozzleTipResult, detect_nozzle


@dataclass(slots=True)
class NozzleReferenceData:
    n: int
    img_name: str
    img: VisionImage
    known_px: Circle
    known_mm: Circle
    circles: list[CircleXYR]


@dataclass(slots=True)
class NozzleReferenceDataSet:
    items: list[NozzleReferenceData]
    camera_transform: CameraTransform


@dataclass(slots=True)
class NozzleDetectionRunResults:
    dataset: NozzleReferenceDataSet
    results: list[NozzleTipResult]

    def items(self) -> Iterable[tuple[NozzleReferenceData, NozzleTipResult]]:
        return zip(self.dataset.items, self.results, strict=True)

    def position_errors(self):
        for ref, result in self.items():
            diff_px = (ref.known_px.xy - result.image.xy).magnitude()
            diff_mm = (ref.known_mm.xy - result.world.xy).magnitude()
            yield HomologousValues(diff_px, diff_mm, camera_transform=self.dataset.camera_transform)

    def size_errors(self):
        for ref, result in self.items():
            diff_px = ref.known_px.r - result.image.r
            diff_mm = ref.known_mm.r - result.world.r
            yield HomologousValues(diff_px, diff_mm, camera_transform=self.dataset.camera_transform)

    def mean_squared_position_error_mm(self):
        errors = np.array([x.world for x in self.position_errors()], dtype=np.float64)
        errors2 = np.square(errors)
        mse = np.mean(errors2, dtype=np.float64)
        return float(mse)

    def dead_center_squared_position_error_mm(self):
        return list(self.position_errors())[6].world ** 2

    def __rich_repr__(self):
        yield "dead_center_squared_position_error_mm", self.dead_center_squared_position_error_mm()
        yield "mean_squared_position_error_mm", self.mean_squared_position_error_mm()
        yield "position_errors", [x.world for x in self.position_errors()]
        yield "size_errors", [x.world for x in self.size_errors()]


def load_nozzle_reference_dataset(nozzle_size: str) -> NozzleReferenceDataSet:
    root = f"v3/bottom-camera/nozzles/{nozzle_size}"
    tomldata = resources.read_toml(f"{root}/dataset.toml")

    camera_data = tomldata["camera"]
    camera = CameraTransform.create_from_known_properties(
        image_size=tuple(camera_data["image_size"]),
        world_location=Vec2D(*camera_data["world_location"]),
        pixels_per_mm=camera_data["pixels_per_mm"],
        flip_y=camera_data["flip_y"],
    )

    items = [
        NozzleReferenceData(
            n=entry["n"],
            img_name=entry["img"],
            img=VisionImage.load(resources.path(f"{root}/{entry["img"]}")),
            known_px=Circle(entry["px"]),
            known_mm=Circle(entry["mm"]),
            circles=entry.get("circles_px", []),
        )
        for entry in tomldata["images"]
    ]

    return NozzleReferenceDataSet(items, camera)


def run_detect_nozzle_against_dataset(dataset: NozzleReferenceDataSet, save_as: str | None = None, **kwargs):
    run_results = NozzleDetectionRunResults(dataset=dataset, results=[])

    for ref in dataset.items:
        img = ref.img.copy()
        result = detect_nozzle(
            img,
            camera_transform=dataset.camera_transform,
            create_checkpoints=save_as is not None,
            **kwargs,
        )

        if save_as:
            ann = Annotator(img.checkpoints[0])
            if result:
                ann.annotate(result)
            ann.annotate(ref.known_px)
            img.checkpoint("known", ann)
            img.checkpoints[-1].save(f"{save_as}-{ref.n}.webp")

        if result is None:
            msg = f"Failed to detect nozzle in {ref.img_name}"
            raise RuntimeError(msg)

        run_results.results.append(result)

    return run_results


def mangle_images(
    dataset: NozzleReferenceDataSet,
    method: Literal["none", "darken", "lighten", "rescale-bright", "rescale-dark", "deep-fry"],
):
    for item in dataset.items:
        match method:
            case "none":
                return
            case "darken":
                item.img = adjust_gamma(item.img, gamma=1.5)
            case "lighten":
                item.img = adjust_gamma(item.img, gamma=0.5)
            case "rescale-bright":
                item.img = rescale_intensity(item.img, out_range=(127, 255))
            case "rescale-dark":
                item.img = rescale_intensity(item.img, out_range=(0, 127))
            case "deep-fry":
                item.img = VisionImage.load(item.img.encode("image/jpeg", quality=0.05))


def _main():
    nozzle_sizes = ("n045", "n08", "n14", "n24", "n40", "n75")
    mangle_methods = ("none", "darken", "lighten", "rescale-bright", "rescale-dark", "deep-fry")

    for nozzle_size in nozzle_sizes:
        rich.print(f"{nozzle_size=}")
        for method in mangle_methods:
            dataset = load_nozzle_reference_dataset(nozzle_size)
            mangle_images(dataset, method)
            results = run_detect_nozzle_against_dataset(
                dataset,
                save_as=f"{nozzle_size}-{method}",
            )
            rich.print(f"{nozzle_size=} {method=} mse={results.mean_squared_position_error_mm()}")


if __name__ == "__main__":
    _main()
