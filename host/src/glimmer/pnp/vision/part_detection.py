# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal, Protocol, override

import numpy as np

from glimmer.common.dataclasses_ext import shallow_asdict
from glimmer.common.geometry import CameraPosedValue, OBBox2D, Vec2DLike
from glimmer.vision import (
    Annotator,
    VisionImage,
    filters,
    morphology,
)
from glimmer.vision.annotation import CoordinateSpace
from glimmer.vision.contours import find_contours
from glimmer.vision.features import (
    canny_edge,
    corners_harris,
    corners_shi_tomasi,
    corners_subpix,
)


class PartDetectionFn(Protocol):
    def __call__(self, img: VisionImage) -> PartDetectionResult | None: ...


@dataclass(kw_only=True, slots=True)
class PartDetector(PartDetectionFn):
    """Wrapper for `detect_part()` that gathers parameters ahead of time. Essentially a fancy `functools.partial()`."""

    part_radius: float
    light_sensitivity: float = 0.5

    # Advanced parameters
    speckle_filter_size: int = 3
    speckle_filter_iterations: int = 3
    create_annotations: bool = False
    speckle_filter_shape: Literal["rect", "circle"] = "circle"

    # Really advanced parameters
    strategy: Literal["contour", "corner"] = "contour"
    crop_padding: int = 15
    crop_size_factor: float = 3
    part_radius_factor: float = 2

    @override
    def __call__(self, img: VisionImage) -> PartDetectionResult | None:
        return detect_part(img, **shallow_asdict(self))


def detect_part(
    img: VisionImage,
    *,
    part_radius: float,
    light_sensitivity: float = 0.5,
    speckle_filter_size: int = 3,
    speckle_filter_iterations: int = 3,
    create_annotations: bool = False,
    # The following parameters are intended to be fixed constants that are the same regardless of which part is being
    # detected. Change with care.
    speckle_filter_shape: Literal["rect", "circle"] = "circle",
    strategy: Literal["contour", "corner"] = "contour",
    crop_padding: int = 15,
    crop_size_factor: float = 3,
    part_radius_factor: float = 2,
) -> PartDetectionResult | None:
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
    _preprocess_image(
        img,
        crop_size=math.ceil((part_radius * 2 * crop_size_factor) + crop_padding),
        threshold_distribution=1.0 - (light_sensitivity * 0.1),
        morph_opening=speckle_filter_iterations > 0,
        morph_iterations=speckle_filter_iterations,
        morph_size=speckle_filter_size,
        morph_shape=speckle_filter_shape,
        create_checkpoints=create_annotations,
    )

    # NOTE: We're currently filtering on the maximum distance from the center of the image, but this could cause issues
    # when the nozzle picks up a part *very* off center. If this becomes an issue, we could look into more sophisticated
    # filtering like finding the centroid of all contours/corners and filering from there.
    max_dist = part_radius * part_radius_factor

    if strategy == "contour":
        obb = _contours_method(
            img,
            max_distance_from_center=max_dist,
            create_annotations=create_annotations,
        )
    else:
        obb = _keypoints_method(
            img,
            max_distance_from_center=max_dist,
            create_annotations=create_annotations,
        )

    if obb is None:
        return None

    result = PartDetectionResult.create_from_image_space(obb, camera_pose=img.camera_pose)

    if create_annotations:
        ann = Annotator(img.first_checkpoint)
        ann.zoom_px(1.5)
        ann.draw_camera_pose()
        result.draw(ann, space="camera")
        img.add_annotation(ann, label=f"result (camera space) = {result.camera:0.1f}")

    return result


class PartDetectionResult(CameraPosedValue[OBBox2D]):
    def draw(self, annotator: Annotator, *, space: CoordinateSpace, **kwargs):
        match space:
            case "image":
                obb = self.image
            case "camera":
                obb = self.camera
            case "world":
                obb = self.world
        annotator.draw_rotated_rect_marker(obb, space=space, **kwargs)


def _preprocess_image(
    img: VisionImage,
    *,
    crop_size: int | None = 700,
    threshold_distribution: float | None = 0.99,
    morph_opening: bool = True,
    morph_shape: Literal["rect", "circle"] = "circle",
    morph_size: int = 3,
    morph_iterations: int = 3,
    create_checkpoints: bool = False,
):
    if create_checkpoints:
        img.add_checkpoint("before preprocessing")

    img.to_grayscale()

    if crop_size:
        img.crop_centered(crop_size, crop_size)

    if create_checkpoints:
        img.add_checkpoint("grayscale + crop")

    if threshold_distribution is not None:
        filters.threshold_distribution(img, p=threshold_distribution)
        if create_checkpoints:
            img.add_checkpoint("threshold")

    if morph_opening and morph_iterations > 0 and morph_size > 0:
        # NOTE: Morphological opening should be *idempotent*! OpenCV is so BROKEN.
        # See: https://www.crisluengo.net/archives/1140/
        shape_fn = morphology.rect if morph_shape == "rect" else morphology.ellipse
        shape = shape_fn(size=morph_size)
        morphology.opening(img, footprint=shape, iterations=morph_iterations)
        if create_checkpoints:
            img.add_checkpoint("opening")

    return img


def _contours_method(
    img: VisionImage,
    *,
    min_contour_length: float = 10,
    max_distance_from_center: float = 0,
    create_annotations: bool = False,
):
    start_checkpoint = img.last_checkpoint if img.checkpoints else img.add_checkpoint("before edge")

    canny_edge(img)

    if create_annotations:
        img.add_checkpoint("canny edge")

    contours = find_contours(
        img,
        use_closed_arc_length=False,
        min_arc_length=min_contour_length,
    )

    if max_distance_from_center:
        centroids = np.array([c.centroid for c in contours])
        mask = _filter_points_by_distance_mask(
            centroids, center=img.camera_pose.image_center, max_distance=max_distance_from_center
        )
        filtered_contours = np.array(contours)[mask]
    else:
        filtered_contours = np.array(contours)
        centroids = []

    if not filtered_contours.size > 0:
        return None

    # Contour annotations
    if create_annotations:
        ann = Annotator(start_checkpoint)
        ann.darken(0.5)
        for contour in filtered_contours:
            color = ann.next_qualitative_color()
            ann.draw_polyline(contour, closed=False, stroke_color=color, thickness=2)
            ann.draw_circle(*contour.centroid, radius=2, fill_color=color)
        ann.draw_circle(
            ann.width / 2,
            ann.height / 2,
            max_distance_from_center,
            stroke_color="#0ff",
            thickness=1,
        )
        img.add_annotation(ann, "contours")

    all_points = np.concat([c.points for c in filtered_contours])

    if not all_points.size > 0:
        return None

    obb = OBBox2D.create_from_points(all_points)
    obb = obb.normalize()

    # Result annotation
    if create_annotations:
        ann = Annotator(start_checkpoint)
        ann.darken(0.5)
        ann.draw_rotated_rect_marker(obb, color="#FFFF00")
        img.add_annotation(ann, f"result (image space) = {obb:0.1f}")

    return obb


def _keypoints_method(
    img: VisionImage,
    *,
    corner_method: Literal["shi-tomasi", "harris"] = "shi-tomasi",
    quality_level: float = 0.1,
    min_distance: float = 1,
    max_corners: int = 1000,
    max_distance_from_center: float = 0,
    subpix_corners: bool = True,
    subpix_window_size: int = 3,
    create_annotations: bool = False,
):
    start_checkpoint = img.last_checkpoint if img.checkpoints else img

    if corner_method == "shi-tomasi":
        corner_fn = corners_shi_tomasi
    else:
        corner_fn = corners_harris

    corner_points = corner_fn(
        img,
        quality_level=quality_level,
        min_distance=min_distance,
        max_corners=max_corners,
    )

    if max_distance_from_center:
        points = _filter_points_by_distance(
            corner_points,
            center=img.camera_pose.image_center,
            max_distance=max_distance_from_center,
        )
    else:
        points = corner_points

    if points.size == 0:
        return None

    if subpix_corners:
        points = corners_subpix(img, corners=points, window_size=subpix_window_size)

    # Keypoints annotation
    if create_annotations:
        ann = Annotator(start_checkpoint)
        ann.darken(0.5)
        for x, y in points:
            ann.draw_circle(x, y, 2, fill_color="auto")
        img.add_annotation(ann, "keypoints")

    obb = OBBox2D.create_from_points(points)
    obb = obb.normalize()

    # Result annotation
    if create_annotations:
        ann = Annotator(start_checkpoint)
        ann.darken(0.5)
        ann.draw_rotated_rect_marker(obb, color="#FFFF00")
        img.add_annotation(ann, f"result (image space) = {obb:0.1f}")

    return obb


def _filter_points_by_distance(points: np.ndarray, *, center: Vec2DLike, max_distance: float):
    mask = _filter_points_by_distance_mask(points, center=center, max_distance=max_distance)
    return points[mask]


def _filter_points_by_distance_mask(points: np.ndarray, *, center: Vec2DLike, max_distance: float):
    if points.size == 0:
        return np.empty_like(points, dtype=bool)

    max_distance_2 = max_distance**2
    offsets = points - center
    distances_2 = np.vecdot(offsets, offsets)
    return distances_2 < max_distance_2
