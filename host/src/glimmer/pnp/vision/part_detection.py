# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Literal

import numpy as np

from glimmer.common.math import OBBox2D, Vec2DLike
from glimmer.vision import (
    Annotator,
    VisionImage,
    filters,
    morphology,
)
from glimmer.vision.contours import find_contours
from glimmer.vision.features import (
    canny_edge,
    corners_harris,
    corners_shi_tomasi,
    corners_subpix,
)


def detect_part(
    img: VisionImage,
):
    pass


def preprocess_image(
    img: VisionImage,
    *,
    crop_size: int | None = 700,
    rescale_intensity: bool = False,
    threshold_distribution: float | None = 0.99,
    morph_opening: bool = True,
    morph_shape: Literal["rect", "circle"] = "circle",
    morph_size: int = 3,
    morph_iterations: int = 3,
    blur: bool = False,
    blur_size: int = 0,
    blur_sigma: float = 0,
    smooth: bool = False,
    create_checkpoints: bool = False,
):
    if create_checkpoints:
        img.add_checkpoint("before preprocessing")

    img.to_grayscale()
    if create_checkpoints:
        img.add_checkpoint("grayscale")

    if crop_size:
        img.crop_centered(crop_size, crop_size)

    if rescale_intensity:
        filters.rescale_intensity(img)
        if create_checkpoints:
            img.add_checkpoint("rescale-intensity")

    if smooth:
        filters.edge_preserving_filter(img)
        if create_checkpoints:
            img.add_checkpoint("smooth")

    if blur:
        filters.blur_gaussian(img, blur_size, blur_sigma)
        if create_checkpoints:
            img.add_checkpoint("blur")

    if threshold_distribution is not None:
        filters.threshold_distribution(img, p=threshold_distribution)
        if create_checkpoints:
            img.add_checkpoint("threshold")

    if morph_opening:
        shape_fn = morphology.rect if morph_shape == "rect" else morphology.ellipse
        shape = shape_fn(size=morph_size)
        morphology.opening(img, footprint=shape, iterations=morph_iterations)
        if create_checkpoints:
            img.add_checkpoint("opening")

    return img


def keypoints_method(
    img: VisionImage,
    *,
    corner_method: Literal["shi-tomasi", "harris"] = "shi-tomasi",
    quality_level: float = 0.1,
    min_distance: float = 2,
    max_corners: int = 500,
    max_distance_from_center: float = 250,
    subpix_corners: bool = True,
    subpix_window_size: int = 3,
    create_annotations: bool = False,
):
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

    points = _filter_points_by_distance(
        corner_points,
        center=img.camera_pose.image_center,
        max_distance=max_distance_from_center,
    )

    if points.size == 0:
        return None

    if subpix_corners:
        points = corners_subpix(img, corners=points, window_size=subpix_window_size)

    obb = OBBox2D.from_points(points)
    obb = obb.normalized()

    # Annotations
    if create_annotations:
        ann = Annotator(img.first_checkpoint)
        ann.darken(0.5)
        for x, y in points:
            ann.draw_circle_px(x, y, 2)
        ann.draw_rotated_rect_px(obb, color="#FFFF00")
        img.add_annotation(ann, "result")

    return obb


def contours_method(
    img: VisionImage,
    *,
    min_contour_length: float = 10,
    max_distance_from_center: float = 250,
    create_annotations: bool = False,
):
    img.add_checkpoint("before edge")
    canny_edge(img)

    contours = find_contours(
        img,
        use_closed_arc_length=False,
        min_arc_length=min_contour_length,
    )

    centroids = np.array([c.centroid for c in contours])

    mask = _filter_points_by_distance_mask(
        centroids, center=img.camera_pose.image_center, max_distance=max_distance_from_center
    )
    contours = np.array(contours)[mask]

    if not contours.size > 0:
        return None

    all_points = np.concat([c.points for c in contours])

    if not all_points.size > 0:
        return None

    obb = OBBox2D.from_points(all_points)
    obb = obb.normalized()

    # Annotations
    if create_annotations:
        ann = Annotator(img.first_checkpoint)
        ann.darken(0.5)
        ann.draw_polylines_px(
            contours,
            closed=True,
            thickness=1,
        )
        ann.draw_rotated_rect_px(obb, color="#FFFF00")
        img.add_annotation(ann, "result")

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
