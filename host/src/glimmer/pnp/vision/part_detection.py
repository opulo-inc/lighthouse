# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import argparse
import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal, Protocol, cast, override

import numpy as np

from glimmer.common import canvas2d
from glimmer.common.dataclasses_ext import shallow_asdict
from glimmer.common.geometry import CameraPosedValue, OBBox2, Vec2Like
from glimmer.common.geometry.camera_pose import CameraPose
from glimmer.common.numpy_ext import Float64x2Array
from glimmer.pnp.errors import DetectionError
from glimmer.vision import (
    Annotation,
    Annotator,
    VisionImage,
)
from glimmer.vision.contours import Contour, find_contours
from glimmer.vision.features import (
    canny_edge,
    corners_harris,
    corners_shi_tomasi,
    corners_subpix,
)
from glimmer.vision.image_grid_chart import ImageGridChart

from .image_processing import preprocess_image

type _ContoursArray = Sequence[Contour]
type _PointsArray = Float64x2Array


class PartDetectionFn(Protocol):
    def __call__(self, image: VisionImage) -> PartDetectionResult: ...


@dataclass(kw_only=True, slots=True)
class PartDetector(PartDetectionFn):
    """Wrapper for `detect_part()` that gathers parameters ahead of time. Essentially a fancy `functools.partial()`."""

    part_diameter_mm: float
    light_sensitivity: float = 0.5

    # Advanced parameters
    speckle_filter_size: int = 3
    speckle_filter_iterations: int = 3
    speckle_filter_shape: Literal["rect", "circle"] = "circle"

    # Really advanced parameters
    strategy: Literal["contour", "corner"] = "contour"
    crop_padding: int = 15
    crop_size_factor: float = 3
    part_diameter_factor: float = 2
    create_detailed_checkpoints: bool = False

    @override
    def __call__(self, image: VisionImage) -> PartDetectionResult:
        return detect_part(image, **shallow_asdict(self))


@dataclass(kw_only=True)
class _ResultCommon:
    # NOTE: These may end up consuming a fair amount of memory if we aren't careful, but typically these are pretty
    # small (1 to 10kB), which is nothing compared to the size of a 720p image (~3MB). We could eagerly "bake" them into
    # an annotation, but that consumes CPU time which is precious on the Raspberry Pi.
    image: VisionImage
    contours: _ContoursArray | None = field(default=None, repr=False)
    corners: _PointsArray | None = field(default=None, repr=False)
    max_distance_from_center: float = 0
    option_part_diameter_mm: float = 0

    def __post_init__(self):
        self.image.timeline.add(annotation=self._create_keypoints_annotation, key="keypoints", label="keypoints")

    def _create_keypoints_annotation(self):
        ann = Annotator(self.image.timeline.end())
        ann.darken(0.5)

        if self.contours is not None:
            for contour in self.contours:
                ann.draw_polyline(
                    contour,
                    closed=False,
                    stroke_color="auto",
                    thickness=1,
                )

        if self.corners is not None:
            for x, y in self.corners:
                ann.draw_crosshairs(
                    x,
                    y,
                    radius=3,
                    stroke_color="auto",
                    thickness=1,
                )

        return ann

    def _start_annotation(self):
        ann = Annotator(self.image.timeline.start())
        search_radius = ann.camera_pose.px_to_mm(self.max_distance_from_center)

        # Basics
        ann.darken(0.3)
        ann.zoom_px(1.5)
        ann.draw_posed_image(self.image.timeline.end(), blend="screen", alpha=0.5)

        ann.draw_camera_pose()
        ann.draw_camera_scale_ruler()

        # Draw search radius
        ann.draw_circle(
            0,
            0,
            radius=search_radius,
            thickness=1,
            space="camera",
        )
        ann.draw_circle(
            0,
            0,
            radius=self.option_part_diameter_mm / 2,
            thickness=1,
            space="camera",
        )

        return ann

    def _create_failed_annotation(self):
        return self._start_annotation()

    def add_failed_annotation(self):
        self.image.timeline.add(annotation=self._create_failed_annotation, key="result", label="no part detected")

    def annotated_image(self) -> Annotation:
        return self.image.timeline.last_annotation()

    def create_chart(self) -> ImageGridChart:
        return self.image.timeline.create_chart()

    def save_chart(self, path: canvas2d.FSPathLike):
        return self.create_chart().save(path)


@dataclass(kw_only=True)
class PartDetectionResult(_ResultCommon):
    obb: CameraPosedValue[OBBox2]

    def __post_init__(self):
        super().__post_init__()
        self.image.timeline.add(
            annotation=self._create_annotation, key="detected-part", label=f"{self.obb.camera:0.2z:sh}"
        )

    @classmethod
    def create(
        cls,
        *,
        image: VisionImage,
        obb: OBBox2,
        contours=None,
        corners=None,
        max_distance_from_center: float = 0,
        option_part_diameter_mm: float = 0,
    ):
        return cls(
            image=image,
            obb=CameraPosedValue.create_from_image_space(obb, camera_pose=image.camera_pose),
            contours=contours,
            corners=corners,
            max_distance_from_center=max_distance_from_center,
            option_part_diameter_mm=option_part_diameter_mm,
        )

    @classmethod
    def create_from_camera_space(
        cls,
        *,
        image: VisionImage,
        obb: OBBox2,
        contours=None,
        corners=None,
        max_distance_from_center: float = 0,
        option_part_diameter_mm: float = 0,
    ):
        return cls(
            image=image,
            obb=CameraPosedValue.create_from_camera_space(obb, camera_pose=image.camera_pose),
            contours=contours,
            corners=corners,
            max_distance_from_center=max_distance_from_center,
            option_part_diameter_mm=option_part_diameter_mm,
        )

    def _create_annotation(self):
        ann = self._start_annotation()

        # Draw detected
        ann.draw_rotated_rect_marker(
            self.obb.camera,
            space="camera",
            color="#0f0",
            fill_alpha=0,
            thickness=1.5,
        )

        return ann


class PartDetectionError(DetectionError):
    def __init__(
        self,
        image: VisionImage,
        contours: _ContoursArray | None = None,
        corners: _PointsArray | None = None,
        max_distance_from_center: float = 0,
        option_part_diameter_mm: float = 0,
    ):
        self.result = _ResultCommon(
            image=image,
            contours=contours,
            corners=corners,
            max_distance_from_center=max_distance_from_center,
            option_part_diameter_mm=option_part_diameter_mm,
        )
        self.result.add_failed_annotation()
        super().__init__(
            "could not detect part",
            image=image,
            annotated_image=self.result.annotated_image(),
        )


def detect_part(
    image: VisionImage,
    *,
    part_diameter_mm: float,
    light_sensitivity: float = 0.5,
    speckle_filter_size: int = 3,
    speckle_filter_iterations: int = 3,
    # The following parameters are intended to be fixed constants that are the same regardless of which part is being
    # detected. Change with care.
    speckle_filter_shape: Literal["rect", "circle"] = "circle",
    strategy: Literal["contour", "corner"] = "contour",
    crop: bool = True,
    crop_padding: int = 15,
    crop_size_factor: float = 3,
    part_diameter_factor: float = 2,
    create_detailed_checkpoints: bool = False,
) -> PartDetectionResult:
    """Detects a part's pose in the given image.

    This approach has some explicit goals:

    1. Work with minimal information about the part. It only requires `part_diameter_mm` to *help* refine the results,
       `part_diameter_mm` can be set to the image size if completely unknown.
    2. Work across varying lighting / exposure conditions. Tuning the `light_sensitivity` parameter per-machine or
       per-part can help accuracy if too many false positive features are detected.
    3. Work well in the prescene of small, bright regions that aren't on the part, for example, the nozzle tip peeking
       from behind an off-center passive part. Tuning the `speckle` parameters can help remove false positive bright
       "specks".

    This is a multi-step process:

    1. Preprocessing
       a. Center crop the image based on the `part_diameter_mm` plus some padding.
       b. Apply a distribution threshold to gather the brightest pixels based on `light_sensitivity`.
       c. Apply morphological opening based on `speckle_filter_size` and `speckle_filter_iterations` to remove noisy
          and small regions.
    2. Feature detection
       a. For the contour method, canny edge is used.
       b. For the corner method, shi-tomasi corner detection is used.
    3. Feature filtering
       a. Features are filtered based on `part_diameter_mm`.
    4. Pose estimation
       a. A minimum envelope (enclosing rotated rectangle) is obtained from the detected and filtered features.

    """
    image.timeline.start()

    # If the part diameter is 0, assume it's unknown and set it to 1/4 of the image width, which will typically
    # catch most parts without being too large.
    if part_diameter_mm <= 0:
        part_diameter_mm = image.camera_pose.px_to_mm(image.height) / 4

    part_diameter_px = image.camera_pose.mm_to_px(part_diameter_mm)

    part_crop_region = math.ceil((part_diameter_px * crop_size_factor) + crop_padding)
    center_fourth_region = int(min(image.width, image.height) / 4)

    if crop:
        crop_size = max(part_crop_region, center_fourth_region)
    else:
        crop_size = None

    preprocess_image(
        image,
        crop_size=crop_size,
        threshold_distribution=1.0 - (light_sensitivity * 0.1),
        morph_opening=speckle_filter_iterations > 0,
        morph_iterations=speckle_filter_iterations,
        morph_size=speckle_filter_size,
        morph_shape=speckle_filter_shape,
        create_checkpoints=create_detailed_checkpoints,
    )

    image.timeline.add_checkpoint(label="preprocessed")

    # NOTE: We're currently filtering on the maximum distance from the center of the image, but this could cause issues
    # when the nozzle picks up a part *very* off center. If this becomes an issue, we could look into more sophisticated
    # filtering like finding the centroid of all contours/corners and filering from there.
    max_dist = part_diameter_px * part_diameter_factor / 2

    if strategy == "contour":
        obb, contours = _contours_method(
            image,
            max_distance_from_center=max_dist,
        )
        corners = None
    else:
        obb, corners = _corners_method(
            image,
            max_distance_from_center=max_dist,
        )
        contours = None

    if obb is None:
        raise PartDetectionError(
            image=image,
            contours=contours,
            corners=corners,
            option_part_diameter_mm=part_diameter_mm,
            max_distance_from_center=max_dist,
        )

    result = PartDetectionResult.create(
        image=image,
        obb=obb,
        contours=contours,
        corners=corners,
        option_part_diameter_mm=part_diameter_mm,
        max_distance_from_center=max_dist,
    )

    return result


def _contours_method(
    image: VisionImage,
    *,
    min_contour_length: float = 10,
    max_distance_from_center: float = 0,
) -> tuple[OBBox2 | None, Sequence[Contour]]:
    # TODO: Revisit if Canny edge is useful here, since our preprocessing step already gives us an image suitable for
    # contour detection.
    canny_edge(image)
    image.timeline.add(label="canny edge")

    contours = find_contours(
        image,
        use_closed_arc_length=False,
        min_arc_length=min_contour_length,
    )

    if max_distance_from_center:
        centroids = cast(_PointsArray, np.array([c.centroid for c in contours], dtype=np.float64))
        mask = _filter_points_by_distance_mask(
            points=centroids,
            center=image.camera_pose.image_center,
            max_distance=max_distance_from_center,
        )
        filtered_contours = np.array(contours)[mask]

    else:
        filtered_contours = np.array(contours)

    if not filtered_contours.size > 0:
        return None, []

    all_points = np.concat([c.points for c in filtered_contours], dtype=np.float64)

    if not all_points.size > 0:
        return None, []

    # NOTE: We must translate the OBBox2 by (0.5, 0.5) because our "points" are *pixels*. Without this, (0, 0) would
    # be the pixel's top-left corner, this makes it the pixel's center.
    obb = OBBox2.create_from_points(all_points)
    obb = obb.translate((0.5, 0.5))
    obb = obb.normalize()

    return obb, cast(_ContoursArray, filtered_contours)


def _corners_method(
    image: VisionImage,
    *,
    corner_method: Literal["shi-tomasi", "harris"] = "shi-tomasi",
    quality_level: float = 0.1,
    min_distance: float = 1,
    max_corners: int = 1000,
    max_distance_from_center: float = 0,
    subpix_corners: bool = True,
    subpix_window_size: int = 3,
) -> tuple[OBBox2 | None, _PointsArray]:
    if corner_method == "shi-tomasi":
        corner_fn = corners_shi_tomasi
    else:
        corner_fn = corners_harris

    corners = corner_fn(
        image,
        quality_level=quality_level,
        min_distance=min_distance,
        max_corners=max_corners,
    )

    if max_distance_from_center:
        corners = _filter_points_by_distance(
            corners,
            center=image.camera_pose.image_center,
            max_distance=max_distance_from_center,
        )

    if corners.size == 0:
        return None, corners

    if subpix_corners:
        corners = corners_subpix(image, corners=corners, window_size=subpix_window_size)

    # Offset all corners by [0.5, 0.5] to recenter them to the center of the pixel instead of the top-left.
    corners += [0.5, 0.5]

    obb = OBBox2.create_from_points(corners)
    obb = obb.normalize()

    return obb, corners


def _filter_points_by_distance(points: _PointsArray, *, center: Vec2Like, max_distance: float) -> _PointsArray:
    mask = _filter_points_by_distance_mask(points, center=center, max_distance=max_distance)
    return cast(_PointsArray, points[mask])


def _filter_points_by_distance_mask(
    points: _PointsArray, *, center: Vec2Like, max_distance: float
) -> np.ndarray[tuple[int], np.dtype[np.bool]]:
    if points.size == 0:
        return np.empty((0,), dtype=np.bool)

    center_ = np.array(center, dtype=np.float64)

    max_distance_2 = max_distance**2
    offsets = points - center_
    distances_2 = np.vecdot(offsets, offsets)
    return distances_2 < max_distance_2


def _main():
    parser = argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--out", "-o", type=Path, default=Path("results.png"))
    parser.add_argument("--pixels-per-mm", type=float, default=74.73)
    parser.add_argument("--diameter-mm", type=float, default=1)
    parser.add_argument("--light-sensitivity", type=float, default=0.5)
    parser.add_argument("--speckle-filter-size", type=int, default=3)
    parser.add_argument("--speckle-filter-iterations", type=int, default=3)

    args = parser.parse_args()

    source = VisionImage.load(
        args.source,
        camera_pose=CameraPose.create_from_known_properties(
            image_size=(1280, 720),
            position=(0, 0),
            pixels_per_mm=args.pixels_per_mm,
            flip_y=True,
        ),
    )

    try:
        result = detect_part(
            source,
            part_diameter_mm=args.diameter_mm,
            light_sensitivity=args.light_sensitivity,
            speckle_filter_size=args.speckle_filter_size,
            speckle_filter_iterations=args.speckle_filter_iterations,
            create_detailed_checkpoints=True,
        )
    except DetectionError as err:
        print("failed to detect part", err)
    else:
        print(result)

    source.timeline.create_chart().save(args.out)


if __name__ == "__main__":
    _main()
