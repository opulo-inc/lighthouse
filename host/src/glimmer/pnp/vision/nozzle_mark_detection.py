# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

from glimmer.common.geometry import CameraPosedValue, Circle
from glimmer.pnp.errors import DetectionError
from glimmer.vision import (
    Annotator,
    VisionImage,
    find_circles_with_known_diameter,
    threshold_sauvola,
)
from glimmer.vision.image_grid_chart import ImageGridChart


@dataclass(kw_only=True)
class NozzleMarkDetectionResult:
    image: VisionImage
    marks: list[CameraPosedValue[Circle]]

    def create_annotations(self):
        key = "mark-results"
        if (ann := self.image.timeline.get_annotation(key)) is not None:
            return ann

        ann = Annotator(self.image.timeline.start())
        ann.darken(0.5)
        ann.draw_camera_pose()

        for n, m in enumerate(self.marks):
            ann.draw_circle_marker(*m.camera, space="camera", label=f"{n}: {m.camera:0.2z:ds} mm")

        return self.image.timeline.add(annotation=ann, key=key, label="mark")

    def create_timeline_chart(self) -> ImageGridChart:
        self.create_annotations()
        return self.image.timeline.create_chart()


def detect_nozzle_marks(
    image: VisionImage,
    *,
    diameter_mm: float = 1,
    margin: float = 0.2,
    crop_size: int | None = 700,
) -> NozzleMarkDetectionResult:
    """Nozzle mark detection using circle-finding.

    This is used to find marks made using the nozzle along with either an ink pad & tape or using marking paper.
    """
    image.timeline.start()

    if crop_size:
        image.crop_centered(crop_size, crop_size)
        image.timeline.add(label="cropped")

    diameter_px = image.camera_pose.mm_to_px(diameter_mm)

    # Apply local thresholding to the image first to accommodate lower-contrast images.
    # The image can be rather low contrast due to the exposure being set for finding clear white, silver, or gold
    # on black, whereas this is a black mark on white/yellow paper. The Sauvola technique is really good for text
    # and therefore good for our little ink mark.
    image = threshold_sauvola(
        image,
        # Using a window size of roughly twice the size of the mark results in pretty good local
        # contrast for the mark.
        window_size=int(diameter_px * 2),
        k=0.2,
    )

    image.timeline.add(label="threshold")

    circles = find_circles_with_known_diameter(
        image=image,
        diameter=diameter_px,
        margin=margin,
        circularity=0.6,
        blur=21,
    )

    if not circles:
        msg = "could not find nozzle mark"
        raise DetectionError(msg, image=image)

    marks = [CameraPosedValue[Circle].create_from_image_space(c, camera_pose=image.camera_pose) for c in circles]

    return NozzleMarkDetectionResult(image=image, marks=marks)
