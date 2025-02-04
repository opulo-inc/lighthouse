# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np

from glimmer.common import resources
from glimmer.vision.annotation import Annotator

from .camera_pose import CameraPose
from .circles import Circle
from .fiducial_detection import FiducialResult, detect_fiducials
from .image import VisionImage
from .spatial_transform import SpatiallyMappedValue


@dataclass(slots=True)
class FiducialReferenceData:
    n: int
    img_name: str
    img: VisionImage
    known_px: Circle
    known_mm: Circle


@dataclass
class FiducialReferenceDataSet:
    items: list[FiducialReferenceData]
    camera: CameraPose


@dataclass(slots=True)
class FiducialDetectionRunResult:
    dataset: FiducialReferenceDataSet
    results: list[FiducialResult]

    def items(self) -> Iterable[tuple[FiducialReferenceData, FiducialResult]]:
        return zip(self.dataset.items, self.results, strict=True)

    def position_errors(self):
        for ref, result in self.items():
            diff_px = (ref.known_px.xy - result.image.xy).magnitude()
            diff_mm = (ref.known_mm.xy - result.camera.xy).magnitude()
            yield SpatiallyMappedValue(src=diff_px, dst=diff_mm, transform=self.dataset.camera.camera.inverse())

    def size_errors(self):
        for ref, result in self.items():
            diff_px = ref.known_px.r - result.image.r
            diff_mm = ref.known_mm.r - result.camera.r
            yield SpatiallyMappedValue(src=diff_px, dst=diff_mm, transform=self.dataset.camera.camera.inverse())

    def mean_squared_position_error_mm(self):
        errors = np.array([x.dst for x in self.position_errors()], dtype=np.float64)
        errors2 = np.square(errors)
        mse = np.mean(errors2, dtype=np.float64)
        return float(mse)

    def __rich_repr__(self):
        yield "mean_squared_position_error_mm", self.mean_squared_position_error_mm()
        yield "position_errors", [x.dst for x in self.position_errors()]
        yield "size_errors", [x.dst for x in self.size_errors()]


def load_fiducial_reference_dataset(name: str) -> FiducialReferenceDataSet:
    root = f"v3/top-camera/{name}"
    tomldata = resources.read_toml(f"{root}/dataset.toml")

    camera_pose_data = tomldata["camera"]
    camera_pose = CameraPose.create_from_known_properties(
        image_size=tuple(camera_pose_data["image_size"]),
        pixels_per_mm=camera_pose_data["pixels_per_mm"],
        flip_y=camera_pose_data["flip_y"],
    )

    items = [
        FiducialReferenceData(
            n=entry["n"],
            img_name=entry["img"],
            img=VisionImage.load(resources.path(f"{root}/{entry["img"]}"), camera_pose=camera_pose),
            known_px=Circle(entry["px"]),
            known_mm=Circle(entry["mm"]),
        )
        for entry in tomldata["images"]
    ]

    return FiducialReferenceDataSet(items, camera_pose)


def run_detect_fiducials_against_dataset(dataset: FiducialReferenceDataSet, save_as: str | None = None, **kwargs):
    run_results = FiducialDetectionRunResult(dataset=dataset, results=[])

    for ref in dataset.items:
        img = ref.img.copy()

        result = detect_fiducials(
            img,
            create_annotations=save_as is not None,
            **kwargs,
        )

        if save_as:
            ann = Annotator(img.first_checkpoint)
            if result:
                for fid in result:
                    fid.draw(ann, space="camera")
            ref.known_px.draw(ann)
            img.add_annotation(ann, "known")
            ann.save(f"{save_as}-{ref.n}.webp")

        if not result:
            msg = f"Failed to detect fiducial in {ref.img_name}"
            raise RuntimeError(msg)

        result = result[0]
        run_results.results.append(result)

    return run_results
