# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence

from .annotation import Annotator
from .camera_space import CameraSpace
from .circles import WorldSpaceCircle, find_circles_with_known_diameter_mm
from .image import VisionImage

type Fiducial = WorldSpaceCircle


def detect_fiducials(
    img: VisionImage,
    *,
    camera: CameraSpace,
    diameter_mm: float = 1,
    margin: float = 0.25,
    create_checkpoints: bool = True,
) -> Sequence[Fiducial]:
    """Basic fiducial detection using circle-finding."""

    start_img = img.checkpoint("start") if create_checkpoints else img

    fids = find_circles_with_known_diameter_mm(
        img=img,
        camera=camera,
        diameter_mm=diameter_mm,
        margin=margin,
    )

    if create_checkpoints:
        ann = Annotator(start_img)
        ann.darken(0.7)
        ann.annotate(camera)
        ann.annotate(fids)
        img.checkpoint("fiducials", ann)

    return fids
