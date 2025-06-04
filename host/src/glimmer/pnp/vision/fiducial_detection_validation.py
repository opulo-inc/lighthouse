# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from collections.abc import Iterable
from dataclasses import dataclass
from functools import partial

import numpy as np

from glimmer.common import resources
from glimmer.common.geometry import CameraPose, Circle, SpatiallyMappedValue
from glimmer.common.geometry.camera_pose import CameraPosedValue
from glimmer.vision import Annotator, VisionImage

from .fiducial_detection import FiducialDetectionResult, detect_fiducials


@dataclass(slots=True)
class FiducialReferenceData:
    n: int
    image_name: str
    image: VisionImage
    known_px: Circle
    known_mm: Circle


@dataclass
class FiducialReferenceDataSet:
    items: list[FiducialReferenceData]
    camera: CameraPose


@dataclass(slots=True)
class FiducialDetectionRunResult:
    dataset: FiducialReferenceDataSet
    results: list[CameraPosedValue[Circle]]

    def items(self) -> Iterable[tuple[FiducialReferenceData, CameraPosedValue[Circle]]]:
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
    camera_pose = CameraPose.create_from_tomldata(tomldata)

    items = [
        FiducialReferenceData(
            n=entry["n"],
            image_name=entry["img"],
            image=VisionImage.load(resources.path(f"{root}/{entry['img']}"), camera_pose=camera_pose),
            known_px=Circle(entry["px"]),
            known_mm=Circle((*entry["mm"], 0.5)),
        )
        for entry in tomldata["images"]
    ]

    return FiducialReferenceDataSet(items, camera_pose)


def run_detect_fiducials_against_dataset(dataset: FiducialReferenceDataSet, **kwargs):
    run_results = FiducialDetectionRunResult(dataset=dataset, results=[])

    for ref in dataset.items:
        img = ref.image.copy()

        result = detect_fiducials(
            img,
            **kwargs,
        )

        img.timeline.add(
            annotation=partial(create_ground_truth_annotation, img, result, ref),
            label="ground truth comparison",
            key="ground-truth",
        )

        result = result.fiducials[0]
        run_results.results.append(result)

    return run_results


def create_ground_truth_annotation(
    img: VisionImage, result: FiducialDetectionResult | None, ref: FiducialReferenceData
) -> Annotator:
    ann = Annotator(img.timeline.start())
    ann.draw_circle_marker(*ref.known_px, space="image", label="ground truth")
    if result:
        for fid in result.fiducials:
            ann.draw_circle_marker(*fid.camera, space="camera", label=f"{fid.camera:0.2z:sh} mm")
    return ann
