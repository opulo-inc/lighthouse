# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import Literal

from glimmer.vision import VisionImage

from . import visual_seeker
from .errors import PickAndPlaceError
from .vision import fiducial_detection
from .vision.result import raise_if_failure


def create_fiducial_seeker(
    *,
    move_fn: visual_seeker.MoveFn,
    capture_image_fn: visual_seeker.CaptureImageFn,
    detection_fn: fiducial_detection.FiducialDetectionFn,
    save_timelines: str | Literal[False] = False,
) -> visual_seeker.VisualSeeker:
    measure_fn = create_fiducial_measure_fn(detection_fn=detection_fn, save_timelines=save_timelines)

    seeker = visual_seeker.VisualSeeker(
        move_fn=move_fn,
        capture_image_fn=capture_image_fn,
        measure_fn=measure_fn,
    )

    return seeker


def create_fiducial_measure_fn(
    *,
    detection_fn: fiducial_detection.FiducialDetectionFn,
    save_timelines: str | Literal[False] = False,
) -> visual_seeker.MeasureFn:
    def measure_fn(image: VisionImage):
        result = detection_fn(image)

        if save_timelines:
            result.create_timeline_chart().save(save_timelines)

        result = raise_if_failure(
            result,
            PickAndPlaceError("could not find fiducial in camera viewport"),
        )

        return result.fiducial.camera.xy

    return measure_fn
