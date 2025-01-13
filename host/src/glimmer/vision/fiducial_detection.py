# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence

from glimmer.vision.concentric_circles import find_concentric_circles

from .annotation import Annotator
from .camera_transform import CameraTransform, HomologousValues
from .circles import Circle
from .image import VisionImage

type Fiducial = HomologousValues[Circle]


def detect_fiducials(
    img: VisionImage,
    *,
    camera_transform: CameraTransform,
    diameter_mm: float = 1,
    margin: float = 0.25,
    create_checkpoints: bool = True,
) -> Sequence[Fiducial] | None:
    """Detects fiducials (or fiducial-like objects) in the given image."""
    radius_px = camera_transform.to_px(diameter_mm / 2)
    min_radius_px = radius_px * (1 - margin / 2)
    max_radius_px = radius_px * (1 + margin / 2)

    groups = find_concentric_circles(
        img,
        blur_ksize=19,
        min_radius=min_radius_px,
        max_radius=max_radius_px,
        canny_high_threshold=220,
        create_checkpoints=create_checkpoints,
    )

    if groups is None:
        return None

    # Return the smallest circle in each group
    smallest_circles = [group[-1] for group in groups]

    fids = camera_transform.all_to_mm(Circle(c) for c in smallest_circles)

    if create_checkpoints:
        ann = Annotator(img.checkpoints[0])
        ann.darken(0.7)
        ann.annotate(camera_transform)
        ann.annotate(fids)
        img.checkpoint("fiducials", ann)

    return fids
