# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal, Protocol, cast, override

import numpy as np

from glimmer.common import canvas2d
from glimmer.common.dataclasses_ext import shallow_asdict
from glimmer.common.geometry import CameraPosedValue, OBBox2D, Vec2DLike
from glimmer.common.numpy_ext import Float64x2Array
from glimmer.pnp.errors import DetectionError
from glimmer.vision import (
    Annotation,
    Annotator,
    VisionImage,
    filters,
    morphology,
)
from glimmer.vision.contours import Contour, find_contours
from glimmer.vision.features import (
    canny_edge,
    corners_harris,
    corners_shi_tomasi,
    corners_subpix,
)
from glimmer.vision.image_grid_chart import ImageGridChart

type _ContoursArray = Sequence[Contour]
type _PointsArray = Float64x2Array


class PartDetectionFn(Protocol):
    def __call__(self, image: VisionImage) -> PartDetectionResult: ...


@dataclass(kw_only=True, slots=True)
class PartDetector(PartDetectionFn):
    """Wrapper for `detect_part()` that gathers parameters ahead of time. Essentially a fancy `functools.partial()`."""

    part_radius: float
    light_sensitivity: float = 0.5

    # Advanced parameters
    speckle_filter_size: int = 3
    speckle_filter_iterations: int = 3
    speckle_filter_shape: Literal["rect", "circle"] = "circle"

    # Really advanced parameters
    strategy: Literal["contour", "corner"] = "contour"
    crop_padding: int = 15
    crop_size_factor: float = 3
    part_radius_factor: float = 2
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
    contours: _ContoursArray | None = None
    corners: _PointsArray | None = None

    def create_annotations(self) -> tuple[Annotation, ...]:
        return (self.create_keypoints_annotation(),)

    def create_keypoints_annotation(self) -> Annotation:
        key = "keypoints"
        if (ann := self.image.timeline.get_annotation(key)) is not None:
            return ann

        ann = Annotator(self.image)
        ann.darken(0.5)

        count = 0

        if self.contours is not None:
            count = len(self.contours)
            for contour in self.contours:
                ann.draw_polyline(contour, closed=False, stroke_color="auto", thickness=1)
                ann.draw_crosshairs(*contour.centroid, radius=3, color="last", thickness=1.5)
        if self.corners is not None:
            count = len(self.corners)
            for x, y in self.corners:
                ann.draw_circle(x, y, 2, fill_color="auto")

        return self.image.timeline.add(annotation=ann, key=key, label=f"{count} keypoints")

    def create_timeline_chart(self) -> ImageGridChart:
        self.create_annotations()
        return self.image.timeline.create_chart()


@dataclass(kw_only=True)
class PartDetectionResult(_ResultCommon):
    obb: CameraPosedValue[OBBox2D]

    @classmethod
    def create(cls, *, image: VisionImage, obb: OBBox2D, contours=None, corners=None):
        return cls(
            image=image,
            obb=CameraPosedValue.create_from_image_space(obb, camera_pose=image.camera_pose),
            contours=contours,
            corners=corners,
        )

    @classmethod
    def create_from_camera_space(cls, *, image: VisionImage, obb: OBBox2D, contours=None, corners=None):
        return cls(
            image=image,
            obb=CameraPosedValue.create_from_camera_space(obb, camera_pose=image.camera_pose),
            contours=contours,
            corners=corners,
        )

    @override
    def create_annotations(self) -> tuple[Annotation, ...]:
        return (*super().create_annotations(), self.create_result_annotation())

    def create_result_annotation(self) -> Annotation:
        key = "part"
        if (ann := self.image.timeline.get_annotation(key)) is not None:
            return ann

        ann = Annotator(self.image.timeline.start())
        ann.darken(0.5)
        ann.zoom_px(1.5)
        ann.draw_camera_pose()

        ann.draw_rotated_rect_marker(self.obb.camera, space="camera", color="#0f0")

        return self.image.timeline.add(annotation=ann, key=key, label=f"{self.obb.camera:0.2z:sh}")


class PartDetectionError(DetectionError):
    def __init__(self, image: VisionImage, contours: _ContoursArray | None = None, corners: _PointsArray | None = None):
        self.result = _ResultCommon(image=image, contours=contours, corners=corners)
        super().__init__("could not detect part", image=image)

    @override
    def save_timeline_chart(self, path: canvas2d.FSPathLike):
        self.result.create_annotations()
        super().save_timeline_chart(path)


def detect_part(
    image: VisionImage,
    *,
    part_radius: float,
    light_sensitivity: float = 0.5,
    speckle_filter_size: int = 3,
    speckle_filter_iterations: int = 3,
    # The following parameters are intended to be fixed constants that are the same regardless of which part is being
    # detected. Change with care.
    speckle_filter_shape: Literal["rect", "circle"] = "circle",
    strategy: Literal["contour", "corner"] = "contour",
    crop_padding: int = 15,
    crop_size_factor: float = 3,
    part_radius_factor: float = 2,
    create_detailed_checkpoints: bool = False,
) -> PartDetectionResult:
    """Detects a part's pose in the given image.

    This approach has some explicit goals:

    1. Work with minimal information about the part. It only requires `part_radius` to *help* refine the results,
       `part_radius` can be set to the image size if completely unknown.
    2. Work across varying lighting / exposure conditions. Tuning the `light_sensitivity` parameter per-machine or
       per-part can help accuracy if too many false positive features are detected.
    3. Work well in the prescene of small, bright regions that aren't on the part, for example, the nozzle tip peeking
       from behind an off-center passive part. Tuning the `speckle` parameters can help remove false positive bright
       "specks".

    This is a multi-step process:

    1. Preprocessing
       a. Center crop the image based on the `part_radius` plus some padding.
       b. Apply a distribution threshold to gather the brightest pixels based on `light_sensitivity`.
       c. Apply morphological opening based on `speckle_filter_size` and `speckle_filter_iterations` to remove noisy
          and small regions.
    2. Feature detection
       a. For the contour method, canny edge is used.
       b. For the corner method, shi-tomasi corner detection is used.
    3. Feature filtering
       a. Features are filtered based on `part_radius`.
    4. Pose estimation
       a. A minimum envelope (enclosing rotated rectangle) is obtained from the detected and filtered features.

    """
    image.timeline.start()

    _preprocess_image(
        image,
        crop_size=math.ceil((part_radius * 2 * crop_size_factor) + crop_padding),
        threshold_distribution=1.0 - (light_sensitivity * 0.1),
        morph_opening=speckle_filter_iterations > 0,
        morph_iterations=speckle_filter_iterations,
        morph_size=speckle_filter_size,
        morph_shape=speckle_filter_shape,
        create_checkpoints=create_detailed_checkpoints,
    )

    # NOTE: We're currently filtering on the maximum distance from the center of the image, but this could cause issues
    # when the nozzle picks up a part *very* off center. If this becomes an issue, we could look into more sophisticated
    # filtering like finding the centroid of all contours/corners and filering from there.
    max_dist = part_radius * part_radius_factor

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
        raise PartDetectionError(image=image, contours=contours, corners=corners)

    result = PartDetectionResult.create(
        image=image,
        obb=obb,
        contours=contours,
        corners=corners,
    )

    return result


def _preprocess_image(
    image: VisionImage,
    *,
    crop_size: int | None = 700,
    threshold_distribution: float | None = 0.99,
    morph_opening: bool = True,
    morph_shape: Literal["rect", "circle"] = "circle",
    morph_size: int = 3,
    morph_iterations: int = 3,
    create_checkpoints: bool = False,
):
    image.timeline.start()
    image.to_grayscale()

    if crop_size:
        image.crop_centered(crop_size, crop_size)

    if create_checkpoints:
        image.timeline.add(label="grayscale + crop")

    if threshold_distribution is not None:
        filters.threshold_distribution(image, p=threshold_distribution)
        if create_checkpoints:
            image.timeline.add(label="threshold")

    if morph_opening and morph_iterations > 0 and morph_size > 0:
        # NOTE: Morphological opening should be *idempotent*! OpenCV is so BROKEN.
        # See: https://www.crisluengo.net/archives/1140/
        shape_fn = morphology.rect if morph_shape == "rect" else morphology.ellipse
        shape = shape_fn(size=morph_size)
        morphology.opening(image, footprint=shape, iterations=morph_iterations)
        if create_checkpoints:
            image.timeline.add(label="opening")

    return image


def _contours_method(
    image: VisionImage,
    *,
    min_contour_length: float = 10,
    max_distance_from_center: float = 0,
) -> tuple[OBBox2D | None, Sequence[Contour]]:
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

    obb = OBBox2D.create_from_points(all_points)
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
) -> tuple[OBBox2D | None, _PointsArray]:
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

    obb = OBBox2D.create_from_points(corners)
    obb = obb.normalize()

    return obb, corners


def _filter_points_by_distance(points: _PointsArray, *, center: Vec2DLike, max_distance: float) -> _PointsArray:
    mask = _filter_points_by_distance_mask(points, center=center, max_distance=max_distance)
    return cast(_PointsArray, points[mask])


def _filter_points_by_distance_mask(
    points: _PointsArray, *, center: Vec2DLike, max_distance: float
) -> np.ndarray[tuple[int], np.dtype[np.bool]]:
    if points.size == 0:
        return np.empty((0,), dtype=np.bool)

    center_ = np.array(center, dtype=np.float64)

    max_distance_2 = max_distance**2
    offsets = points - center_
    distances_2 = np.vecdot(offsets, offsets)
    return distances_2 < max_distance_2
