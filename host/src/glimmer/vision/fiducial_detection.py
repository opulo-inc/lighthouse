# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence

from .annotation import Annotator
from .circles import CameraPosedCircle, Circle
from .concentric_circles import find_concentric_circles
from .image import VisionImage


class FiducialResult(CameraPosedCircle):
    pass


def detect_fiducials(
    img: VisionImage,
    *,
    diameter_mm: float = 1,
    margin: float = 0.25,
    create_annotations: bool = True,
) -> Sequence[FiducialResult] | None:
    """Detects fiducials (or fiducial-like objects) in the given image."""
    radius_px = img.camera_pose.mm_to_px(diameter_mm / 2)
    min_radius_px = radius_px * (1 - margin / 2)
    max_radius_px = radius_px * (1 + margin / 2)

    groups = find_concentric_circles(
        img,
        blur_ksize=19,
        min_radius=min_radius_px,
        max_radius=max_radius_px,
        canny_high_threshold=220,
        create_annotations=create_annotations,
    )

    if groups is None:
        return None

    # Grab the smallest circle in each group
    smallest_circles = [group[-1] for group in groups]

    # Apply the camera pose to transform image space circles into the world and camera space fiducials.
    fiducials = [FiducialResult.from_image_space(Circle(c), camera_pose=img.camera_pose) for c in smallest_circles]

    if create_annotations:
        ann = Annotator(img.first_checkpoint)
        ann.darken(0.7)
        ann.draw_camera_pose()

        for n, fiducial in enumerate(fiducials):
            ann.draw_circle(*fiducial.camera, space="camera", label=f"{n}: {fiducial.camera.label} mm")

        img.add_annotation(ann, "fiducials")

    return fiducials
