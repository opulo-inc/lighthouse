# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np
import rich

from glimmer.common import resources
from glimmer.common.math import Vec2D

from ._test_helpers import mangle_image
from .annotation import Annotator
from .camera_pose import CameraPose
from .circles import Circle, CircleXYR
from .image import VisionImage
from .nozzle_detection import NozzleTipResult, detect_nozzle
from .spatial_transform import SpatiallyMappedValue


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
    camera: CameraPose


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
            yield SpatiallyMappedValue(src=diff_px, dst=diff_mm, transform=self.dataset.camera.camera.inverse())

    def size_errors(self):
        for ref, result in self.items():
            diff_px = ref.known_px.r - result.image.r
            diff_mm = ref.known_mm.r - result.world.r
            yield SpatiallyMappedValue(src=diff_px, dst=diff_mm, transform=self.dataset.camera.camera.inverse())

    def mean_squared_position_error_mm(self):
        errors = np.array([x.dst for x in self.position_errors()], dtype=np.float64)
        errors2 = np.square(errors)
        mse = np.mean(errors2, dtype=np.float64)
        return float(mse)

    def dead_center_squared_position_error_mm(self):
        return list(self.position_errors())[6].dst ** 2

    def __rich_repr__(self):
        yield "dead_center_squared_position_error_mm", self.dead_center_squared_position_error_mm()
        yield "mean_squared_position_error_mm", self.mean_squared_position_error_mm()
        yield "position_errors", [x.dst for x in self.position_errors()]
        yield "size_errors", [x.dst for x in self.size_errors()]


def load_nozzle_reference_dataset(nozzle_size: str) -> NozzleReferenceDataSet:
    root = f"v3/bottom-camera/nozzles/{nozzle_size}"
    tomldata = resources.read_toml(f"{root}/dataset.toml")

    camera_pose_data = tomldata["camera"]
    camera_pose = CameraPose.create_from_known_properties(
        image_size=tuple(camera_pose_data["image_size"]),
        position=Vec2D(*camera_pose_data["world_position"]),
        pixels_per_mm=camera_pose_data["pixels_per_mm"],
        flip_y=camera_pose_data["flip_y"],
    )

    items = [
        NozzleReferenceData(
            n=entry["n"],
            img_name=entry["img"],
            img=VisionImage.load(resources.path(f"{root}/{entry["img"]}"), camera_pose=camera_pose),
            known_px=Circle(entry["px"]),
            known_mm=Circle(entry["mm"]),
            circles=entry.get("circles_px", []),
        )
        for entry in tomldata["images"]
    ]

    return NozzleReferenceDataSet(items, camera_pose)


def run_detect_nozzle_against_dataset(dataset: NozzleReferenceDataSet, save_as: str | None = None, **kwargs):
    run_results = NozzleDetectionRunResults(dataset=dataset, results=[])

    for ref in dataset.items:
        img = ref.img.copy()
        result = detect_nozzle(
            img,
            create_annotations=save_as is not None,
            **kwargs,
        )

        if save_as:
            ann = Annotator(img.first_checkpoint)
            if result:
                result.draw(ann, space="camera")

            ref.known_px.draw(ann)
            img.add_annotation(ann, "known")
            ann.save(f"{save_as}-{ref.n}.webp")

        if result is None:
            msg = f"Failed to detect nozzle in {ref.img_name}"
            raise RuntimeError(msg)

        run_results.results.append(result)

    return run_results


def _main():
    nozzle_sizes = ("n045", "n08", "n14", "n24", "n40", "n75")
    mangle_methods = ("none", "darken", "lighten", "rescale-bright", "rescale-dark", "deep-fry")

    for nozzle_size in nozzle_sizes:
        rich.print(f"{nozzle_size=}")
        for method in mangle_methods:
            dataset = load_nozzle_reference_dataset(nozzle_size)

            for item in dataset.items:
                item.img = mangle_image(item.img, method=method, amount=0.5)

            results = run_detect_nozzle_against_dataset(
                dataset,
                save_as=f"{nozzle_size}-{method}",
            )

            rich.print(f"{nozzle_size=} {method=} mse={results.mean_squared_position_error_mm()}")


if __name__ == "__main__":
    _main()
