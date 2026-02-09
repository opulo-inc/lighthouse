# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import argparse
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, override

from rich import print

from glimmer.common import canvas2d
from glimmer.common.dataclasses_ext import shallow_asdict
from glimmer.common.geometry import CameraPosedValue, Circle, Vec2
from glimmer.common.geometry.camera_pose import CameraPose
from glimmer.common.geometry.circle import TupleXYR
from glimmer.pnp.errors import DetectionError
from glimmer.pnp.vision.image_processing import preprocess_image
from glimmer.vision import Annotation, Annotator, VisionImage, find_nested_circles
from glimmer.vision.image_grid_chart import ImageGridChart


class NozzleDetectionFn(Protocol):
    def __call__(self, image: VisionImage) -> NozzleDetectionResult: ...


@dataclass(kw_only=True, slots=True)
class NozzleDetector(NozzleDetectionFn):
    """Wrapper for `detect_nozzle()` that gathers parameters ahead of time. Essentially a fancy `functools.partial()`."""

    min_radius: float = 1
    max_radius: float = 700

    # Advanced parameters
    light_sensitivity: float = 0.5
    min_circularity: float = 0.9
    blur_ksize: int = 7
    circle_filter_position_tolerance: float = 10
    circle_filter_radius_tolerance: float = 10
    crop: bool = True

    @override
    def __call__(self, image: VisionImage) -> NozzleDetectionResult:
        return detect_nozzle(image, **shallow_asdict(self))


@dataclass(kw_only=True, slots=True)
class NozzleDetectionResult:
    image: VisionImage
    tip: CameraPosedValue[Circle]
    circles: Sequence[Circle]

    def __post_init__(self):
        self.image.timeline.add(annotation=self._create_annotation, key="nozzle", label="nozzle")

    @classmethod
    def create(cls, *, image: VisionImage, circles: Sequence[TupleXYR]):
        tip_px = Circle(circles[-1])

        tip = CameraPosedValue[Circle].create_from_image_space(
            tip_px,
            camera_pose=image.camera_pose,
        )

        camera_circles = [Circle(c).transform(image.camera_pose.camera.reverse) for c in circles]

        return cls(image=image, tip=tip, circles=camera_circles)

    def _create_annotation(self):
        ann = Annotator(self.image.timeline.start())

        # Basics
        ann.darken(0.5)
        ann.zoom_px(3)
        ann.draw_posed_image(self.image.timeline.end(), blend="screen")
        ann.draw_camera_pose()
        ann.draw_camera_scale_ruler()

        # Draw detected circles
        for c in self.circles:
            ann.draw_circle(*c, space="camera", stroke_color="auto", fill_color=None, thickness=1.8)

        # Draw detected nozzle tip position
        ann.draw_crosshairs(*self.tip.camera.center, space="camera", color="#0f0", radius=5, thickness=2)
        ann.draw_circle_marker(
            *self.tip.camera,
            space="camera",
            label=f"{self.tip.camera:0.2f:ds} mm",
            color="#0f0",
            thickness=3,
        )

        return ann

    @property
    def annotated_image(self) -> Annotation:
        return self.image.timeline.get_annotation("nozzle")

    def create_chart(self) -> ImageGridChart:
        return self.image.timeline.create_chart()

    def save_chart(self, path: canvas2d.FSPathLike):
        return self.create_chart().save(path)


def detect_nozzle(
    image: VisionImage,
    *,
    min_radius: float = 1,  # pixels
    max_radius: float = 500,  # pixels
    min_circularity: float = 0.9,
    light_sensitivity: float = 0.5,
    blur_ksize: int = 7,
    circle_filter_position_tolerance: float = 10,
    circle_filter_radius_tolerance: float = 10,
    crop: bool = True,
) -> NozzleDetectionResult:
    """Nozzle tip detection using nested circle analysis.

    Parameters:
    - `min_circularity` determines how circular candidate contours must be. In testing, `0.92` appears to be a good
      value for this for a variety of nozzles. Lower values start including false circles, higher values, especially
      above `0.95`, end up excluding very small circles which generally harms the overall result.

    See `find_nested_circles()` for details on other parameters. The defaults here are chosen specifically for
    nozzle detection.
    """
    preprocess_image(
        image,
        crop_size=image.height if crop else None,
        threshold_distribution=1.0 - (light_sensitivity * 0.14),
    )

    circle_results = find_nested_circles(
        image,
        min_radius=min_radius,
        max_radius=max_radius,
        min_circularity=min_circularity,
        blur_ksize=blur_ksize,
        canny_high_threshold=200,
        circle_filter_position_tolerance=circle_filter_position_tolerance,
        circle_filter_radius_tolerance=circle_filter_radius_tolerance,
        grouping_radial_tolerance_factor=1.02,
    )

    if not circle_results.groups:
        msg = "could not detect nozzle tip - no circular regions found"
        # TODO: Provide an annotated image here.
        raise DetectionError(msg, image=image)

    # If there's more than one group of circles, use heuristics to determine which is the nozzle. The first heuristic
    # is that if one group has many more circles than all others, that is most likely the nozzle. This heuristic can
    # leave more than one group if there are multiple groups with the same number of circles.
    if len(circle_results.groups) > 1:
        # Eliminate all groups with fewer circles than the group with the most circles.
        max_group_size = max(len(g) for g in circle_results.groups)
        circle_groups = [g for g in circle_results.groups if len(g) >= max_group_size]
    else:
        circle_groups = circle_results.groups

    # If there's still more than one group, use the second heuristic: the remaining group closest to the camera center
    # is most likely the nozzle.
    if len(circle_groups) > 1:
        center = image.camera_pose.image_center
        largest_circles = [group[0] for group in circle_groups]
        distances = [(center - Vec2(x, y)).squared_magnitude() for x, y, _ in largest_circles]
        sorted_indexes = sorted(enumerate(distances), key=lambda v: v[1])
        circles = circle_groups[sorted_indexes[0][0]]

    # At this point there is only one group left.
    circles = circle_groups[0]

    if not circles:
        msg = "could not detect nozzle tip - no circular regions remain after filtering"
        # TODO: Provide an annotated image here.
        raise DetectionError(msg, image=image)

    return NozzleDetectionResult.create(image=image, circles=circles)


def _main():
    parser = argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--out", "-o", type=Path, default=Path("results.png"))
    parser.add_argument("--light-sensitivity", type=float, default=0.5)
    parser.add_argument("--pixels-per-mm", type=float, default=29)

    args = parser.parse_args()

    source = VisionImage.load(
        args.source,
        camera_pose=CameraPose.create_from_known_properties(
            image_size=(1280, 720),
            position=(0, 0),
            pixels_per_mm=args.pixels_per_mm,
            flip_y=True,
        ),
    )

    result = detect_nozzle(
        source,
        light_sensitivity=args.light_sensitivity,
    )

    print("# Result")

    print("Detected circles:")
    for circle in result.circles:
        print(f"- {circle:0.4z:s}")

    source.timeline.create_chart().save(args.out)


if __name__ == "__main__":
    _main()
