# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np
import rich

from glimmer.common import resources
from glimmer.common.math import Vec2D
from glimmer.vision.annotation import Annotator

from .camera_space import CameraSpace, CameraSpaceValues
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


def load_nozzle_dataset(nozzle_size: str):
    root = f"v3/bottom-camera/nozzles/{nozzle_size}"
    tomldata = resources.read_toml(f"{root}/dataset.toml")

    camera_data = tomldata["camera"]
    camera_space = CameraSpace.create_from_known_properties(
        image_size=tuple(camera_data["image_size"]),
        world_location=Vec2D(*camera_data["world_location"]),
        pixels_per_mm=camera_data["pixels_per_mm"],
        flip_y=camera_data["flip_y"],
    )

    reference_data = [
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

    return reference_data, camera_space


@dataclass(slots=True)
class NozzleDetectionRunResults:
    dataset: list[NozzleReferenceData]
    camera: CameraSpace
    results: list[NozzleTipResult]

    def items(self) -> Iterable[tuple[NozzleReferenceData, NozzleTipResult]]:
        return zip(self.dataset, self.results, strict=True)

    def position_errors(self):
        for ref, result in self.items():
            diff_px = (ref.known_px.xy - result.image.xy).magnitude()
            diff_mm = (ref.known_mm.xy - result.world.xy).magnitude()
            yield CameraSpaceValues(diff_px, diff_mm, camera=self.camera)

    def size_errors(self):
        for ref, result in self.items():
            diff_px = ref.known_px.r - result.image.r
            diff_mm = ref.known_mm.r - result.world.r
            yield CameraSpaceValues(diff_px, diff_mm, camera=self.camera)

    def mean_squared_position_error_mm(self):
        errors = np.array([x.world for x in self.position_errors()], dtype=np.float64)
        errors2 = np.square(errors)
        mse = np.mean(errors2, dtype=np.float64)
        return mse

    def dead_center_squared_position_error_mm(self):
        return list(self.position_errors())[6].world ** 2

    def __rich_repr__(self):
        yield "dead_center_squared_position_error_mm", self.dead_center_squared_position_error_mm()
        yield "mean_squared_position_error_mm", self.mean_squared_position_error_mm()
        yield "position_errors", [x.world for x in self.position_errors()]
        yield "size_errors", [x.world for x in self.size_errors()]


def run_detect_nozzle_against_known_data(nozzle_size: str, save_as: str | None = None, **kwargs):
    dataset, cameraspace = load_nozzle_dataset(nozzle_size)

    run_results = NozzleDetectionRunResults(dataset=dataset, camera=cameraspace, results=[])

    for ref in dataset:
        img = ref.img.copy()
        result = detect_nozzle(
            img,
            camera=cameraspace,
            create_checkpoints=save_as is not None,
            **kwargs,
        )

        if save_as:
            ann = Annotator(img)
            ann.darken(0.7)
            if result:
                ann.annotate(result)
            ann.annotate(ref.known_px)
            img.checkpoint("known", ann)
            img.save_checkpoints(f"{save_as}-{ref.n}.webp")

        if result is None:
            msg = f"Failed to detect nozzle in {ref.img_name}"
            raise RuntimeError(msg)

        run_results.results.append(result)

    return run_results


def _main():
    nozzle_sizes = ("n045", "n08", "n14", "n24", "n40", "n75")
    for nozzle_size in nozzle_sizes:
        rich.print(f"{nozzle_size=}")
        results = run_detect_nozzle_against_known_data(
            nozzle_size,
            save_as=f"{nozzle_size}",
        )
        rich.print(results)


if __name__ == "__main__":
    _main()
