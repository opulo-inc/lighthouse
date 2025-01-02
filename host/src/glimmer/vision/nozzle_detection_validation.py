# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from collections.abc import Iterable

import numpy as np
from attr import dataclass

from glimmer.common import resources
from glimmer.common.math import Vec2D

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


def run_detect_nozzle_against_known_data(nozzle_size: str):
    dataset, cameraspace = load_nozzle_dataset(nozzle_size)

    results = NozzleDetectionRunResults(dataset=dataset, camera=cameraspace, results=[])

    for ref in dataset:
        result = detect_nozzle(ref.img, camera=cameraspace, create_checkpoints=False)
        results.results.append(result)

    return results
