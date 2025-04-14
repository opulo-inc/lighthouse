# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol, override

from glimmer.common.dataclasses_ext import shallow_asdict
from glimmer.common.geometry import CameraPosedValue, Circle, Vec2D
from glimmer.common.geometry.circle import TupleXYR
from glimmer.pnp.errors import DetectionError
from glimmer.vision import Annotation, Annotator, VisionImage, find_concentric_circles
from glimmer.vision.image_grid_chart import ImageGridChart


class NozzleDetectionFn(Protocol):
    def __call__(self, image: VisionImage) -> NozzleDetectionResult: ...


@dataclass(kw_only=True, slots=True)
class NozzleDetector(NozzleDetectionFn):
    """Wrapper for `detect_nozzle()` that gathers parameters ahead of time. Essentially a fancy `functools.partial()`."""

    min_radius: float = 1
    max_radius: float = 700

    # Advanced parameters
    min_circularity: float = 0.9
    blur_ksize: int = 7
    canny_high_threshold: int = 200
    circle_filter_position_tolerance: float = 10
    circle_filter_radius_tolerance: float = 10
    crop_size: int | None = 700

    @override
    def __call__(self, image: VisionImage) -> NozzleDetectionResult:
        return detect_nozzle(image, **shallow_asdict(self))


@dataclass(kw_only=True, slots=True)
class NozzleDetectionResult:
    image: VisionImage
    tip: CameraPosedValue[Circle]
    circles: Sequence[Circle]

    @classmethod
    def create(cls, *, image: VisionImage, circles: Sequence[TupleXYR]):
        tip_px = Circle(circles[-1])
        tip = CameraPosedValue[Circle].create_from_image_space(tip_px, camera_pose=image.camera_pose)

        camera_circles = [Circle(c).transform(image.camera_pose.camera.reverse) for c in circles]

        return cls(image=image, tip=tip, circles=camera_circles)

    def create_annotations(self) -> Annotation:
        key = "nozzle-results"
        if (ann := self.image.timeline.get_annotation(key)) is not None:
            return ann

        ann = Annotator(self.image.timeline.start())
        ann.darken(0.5)
        ann.draw_camera_pose()

        for c in self.circles:
            ann.draw_circle(*c, space="camera", stroke_color="auto", fill_color=None, thickness=2)

        ann.draw_circle_marker(*self.tip.camera, space="camera", label=f"{self.tip.camera:0.2f:ds} mm", color="#0f0")

        return self.image.timeline.add(annotation=ann, key=key, label="nozzle")

    def create_timeline_chart(self) -> ImageGridChart:
        self.create_annotations()
        return self.image.timeline.create_chart()


def detect_nozzle(
    image: VisionImage,
    *,
    min_radius: float = 1,
    max_radius: float = 700,
    min_circularity: float = 0.9,
    blur_ksize: int = 7,
    canny_high_threshold: int = 200,
    circle_filter_position_tolerance: float = 10,
    circle_filter_radius_tolerance: float = 10,
    crop_size: int | None = 700,
) -> NozzleDetectionResult:
    """Nozzle tip detection using concentric circle analysis.

    Parameters:
    - `min_circularity` determines how circular candidate contours must be. In testing, `0.92` appears to be a good
      value for this for a variety of nozzles. Lower values start including false circles, higher values, especially
      above `0.95`, end up excluding very small circles which generally harms the overall result.

    See `find_concentric_circles()` for details on other parameters. The defaults here are chosen specifically for
    nozzle detection.
    """
    image.timeline.start()

    if crop_size:
        image.crop_centered(crop_size, crop_size)
        image.timeline.add(label="cropped")

    circle_groups = find_concentric_circles(
        image,
        min_radius=min_radius,
        max_radius=max_radius,
        min_circularity=min_circularity,
        blur_ksize=blur_ksize,
        canny_high_threshold=canny_high_threshold,
        circle_filter_position_tolerance=circle_filter_position_tolerance,
        circle_filter_radius_tolerance=circle_filter_radius_tolerance,
        # TODO: At some point it would be nice to expose this for debugging.
        create_annotations=False,
    )

    if not circle_groups:
        msg = "could not detect nozzle tip - no circular regions found"
        raise DetectionError(msg, image=image)

    # If there's more than one group of circles, find the group closest to the center of the camera.
    if len(circle_groups) == 1:
        circles = circle_groups[0]
    else:
        center = image.camera_pose.image_center
        largest_circles = [group[0] for group in circle_groups]
        distances = [(center - Vec2D(x, y)).squared_magnitude() for x, y, _ in largest_circles]
        sorted_indexes = sorted(enumerate(distances), key=lambda v: v[1])
        circles = circle_groups[sorted_indexes[0][0]]

    # Step 5: Choose the nozzle position as the smallest remaining circle, as, at this point, it should be the smallest
    # circle in a series of concentric circles.

    if not circles:
        # TODO: It might be nice to include the unfiltered circles for debugging purposes.
        msg = "could not detect nozzle tip - no circular regions remain after filtering"
        raise DetectionError(msg, image=image)

    return NozzleDetectionResult.create(image=image, circles=circles)
