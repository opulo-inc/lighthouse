# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.vision import VisionImage

from . import visual_seeker
from .vision import nozzle_detection


def create_nozzle_seeker(
    *,
    move_fn: visual_seeker.MoveFn,
    capture_image_fn: visual_seeker.CaptureImageFn,
    detection_fn: nozzle_detection.NozzleDetectionFn,
) -> visual_seeker.VisualSeeker:
    measure_fn = create_nozzle_measure_fn(detection_fn=detection_fn)

    seeker = visual_seeker.VisualSeeker(
        move_fn=move_fn,
        capture_image_fn=capture_image_fn,
        measure_fn=measure_fn,
    )

    return seeker


def create_nozzle_measure_fn(
    *,
    detection_fn: nozzle_detection.NozzleDetectionFn,
) -> visual_seeker.MeasureFn:
    def measure_fn(image: VisionImage):
        result = detection_fn(image)

        # NOTE: Offset must be negated here since the nozzle is moving within the camera's frame instead
        # of the other way around.
        return -result.tip.camera.xy

    return measure_fn
