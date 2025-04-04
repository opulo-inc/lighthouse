# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence

from glimmer.common.geometry import CameraPosedValue, Circle
from glimmer.vision import (
    Annotator,
    VisionImage,
    find_circles_with_known_diameter,
    threshold_sauvola,
)


class NozzleMarkResult(CameraPosedValue[Circle]):
    pass


def detect_nozzle_marks(
    img: VisionImage,
    *,
    diameter_mm: float = 1,
    margin: float = 0.2,
    create_annotations: bool = True,
) -> Sequence[NozzleMarkResult]:
    """Nozzle mark detection using circle-finding.

    This is used to find marks made using the nozzle along with either an ink pad & tape or using marking paper.
    """
    start_img = img.add_checkpoint("start") if create_annotations else img

    diameter_px = img.camera_pose.mm_to_px(diameter_mm)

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

    circles = find_circles_with_known_diameter(
        img=img,
        diameter=diameter_px,
        margin=margin,
        circularity=0.6,
        blur=21,
    )

    marks = [NozzleMarkResult.create_from_image_space(c, camera_pose=img.camera_pose) for c in circles]

    if create_annotations:
        ann = Annotator(start_img)
        ann.darken(0.7)
        ann.draw_camera_pose()
        for n, mark in enumerate(marks):
            ann.draw_circle_marker(*mark.camera, space="camera", label=f"{n}: {mark.camera:0.2f:ds} mm")
        img.add_annotation(ann, "marks")

    return marks
