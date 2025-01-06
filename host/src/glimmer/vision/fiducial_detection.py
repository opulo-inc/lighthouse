# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence

from .annotation import Annotator
from .camera_transform import CameraTransform, HomologousValues
from .circles import Circle, find_circles_with_known_diameter
from .image import VisionImage

type Fiducial = HomologousValues[Circle]


def detect_fiducials(
    img: VisionImage,
    *,
    camera_transform: CameraTransform,
    diameter_mm: float = 1,
    margin: float = 0.25,
    create_checkpoints: bool = True,
) -> Sequence[Fiducial]:
    """Basic fiducial detection using circle-finding."""

    start_img = img.checkpoint("start") if create_checkpoints else img

    diameter_px = camera_transform.to_px(diameter_mm)

    circles = find_circles_with_known_diameter(
        img=img,
        diameter=diameter_px,
        margin=margin,
    )

    fids = camera_transform.all_to_mm(circles)

    if create_checkpoints:
        ann = Annotator(start_img)
        ann.darken(0.7)
        ann.annotate(camera_transform)
        ann.annotate(fids)
        img.checkpoint("fiducials", ann)

    return fids
