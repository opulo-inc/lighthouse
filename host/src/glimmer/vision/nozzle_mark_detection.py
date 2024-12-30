# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence

from .annotation import Annotator
from .camera_space import CameraSpace
from .circles import WorldSpaceCircle, find_circles_with_known_diameter_mm
from .filters import threshold_sauvola
from .image import VisionImage

type Fiducial = WorldSpaceCircle


def detect_nozzle_marks(
    img: VisionImage,
    *,
    camera: CameraSpace,
    diameter_mm: float = 1,
    margin: float = 0.2,
    create_checkpoints: bool = True,
) -> Sequence[Fiducial]:
    """Nozzle mark detection using circle-finding.

    This is used to find marks made using the nozzle along with either an ink pad & tape or using marking paper.
    """

    start_img = img.checkpoint("start") if create_checkpoints else img

    diameter_px = camera.mm_to_pixels(diameter_mm)

    # Apply local thresholding to the image first to accommodate lower-contrast images.
    # The image can be rather low contrast due to the exposure being set for finding clear white, silver, or gold
    # on black, whereas this is a black mark on white/yellow paper. The Sauvola technique is really good for text
    # and therefore good for our little ink mark.
    img = threshold_sauvola(
        img,
        # Using a window size of roughly twice the size of the mark results in pretty good local
        # contrast for the mark.
        window_size=int(diameter_px * 2),
        k=0.2,
    )

    marks = find_circles_with_known_diameter_mm(
        img=img,
        camera=camera,
        diameter_mm=diameter_mm,
        margin=margin,
        circularity=0.6,
        blur=21,
    )

    if create_checkpoints:
        ann = Annotator(start_img)
        ann.darken(0.7)
        ann.annotate(camera)
        ann.annotate(marks)
        img.checkpoint("marks", ann)

    return marks
