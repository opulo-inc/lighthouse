# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, override

from rich import print

from glimmer.common import canvas2d, colormaps
from glimmer.common.dataclasses_ext import shallow_asdict
from glimmer.common.geometry import CameraPosedValue, Circle
from glimmer.common.geometry.camera_pose import CameraPose
from glimmer.common.geometry.scalar import format_scalar
from glimmer.common.geometry.vec2 import Vec2
from glimmer.pnp.errors import DetectionError
from glimmer.vision import Annotation, Annotator, VisionImage, find_nested_circles
from glimmer.vision.circles import sort_circles_by_distance_from_point_closest_first
from glimmer.vision.image_grid_chart import ImageGridChart
from glimmer.vision.nested_circles import FindNestedCirclesResult

from .image_processing import preprocess_image


class FiducialDetectionFn(Protocol):
    def __call__(self, image: VisionImage) -> FiducialDetectionResult: ...


@dataclass(kw_only=True, slots=True)
class FiducialDetector(FiducialDetectionFn):
    """Wrapper for `detect_fiducials()` that gathers parameters ahead of time. Essentially a fancy `functools.partial()`."""

    diameter_mm: float = 1
    margin: float = 0.25
    light_sensitivity: float = 0.5

    @override
    def __call__(self, image: VisionImage) -> FiducialDetectionResult:
        return detect_fiducials(image, **shallow_asdict(self))


@dataclass(kw_only=True, slots=True, frozen=True)
class FiducialDetectionResult:
    image: VisionImage
    fiducials: list[CameraPosedValue[Circle]]
    circles: FindNestedCirclesResult
    option_diameter_mm: float
    option_margin: float
    min_radius_px: float
    max_radius_px: float
    nom_radius_px: float

    def __post_init__(self):
        self.image.timeline.add(
            annotation=self._create_annotation, key="detected-fiducials", label=f"{len(self.fiducials)} fiducials"
        )

    @property
    def fiducial(self) -> CameraPosedValue[Circle]:
        if not self.fiducials:
            raise DetectionError(
                msg="no fiducials found",
                image=self.image,
                annotated_image=self.annotated_image,
            )
        return self.fiducials[0]

    @property
    def annotated_image(self) -> Annotation:
        return self.image.timeline.last_annotation()

    def create_chart(self) -> ImageGridChart:
        return self.image.timeline.create_chart()

    def save_chart(self, path: canvas2d.FSPathLike):
        return self.create_chart().save(path)

    def _create_annotation(self):
        ann = Annotator(self.image.timeline.start())

        # Basics
        ann.darken(0.75)
        ann.draw_posed_image(self.image.timeline.end(), blend="screen")
        ann.draw_camera_pose()
        ann.draw_camera_scale_ruler()

        # Draw search criteria
        min_r, nom_r, max_r = self.min_radius_px, self.nom_radius_px, self.max_radius_px
        xy = Vec2(12, 50) + Vec2(max_r, max_r)

        ann.draw_circle(
            *xy,
            radius=max_r,
            space="image",
            fill_color="#000",
            stroke_color="#FFF",
        )
        ann.draw_circle(
            *xy,
            radius=nom_r,
            space="image",
            fill_color=None,
            stroke_color=colormaps.nth(colormaps.qualitative_light(), 1),
            thickness=2,
        )
        ann.draw_circle(
            *xy,
            radius=min_r,
            space="image",
            fill_color=None,
            stroke_color=colormaps.nth(colormaps.qualitative_light(), 4),
            thickness=2,
        )
        ann.draw_label(
            *(xy + Vec2(0, max_r + 5)),
            text=f"{format_scalar(self.option_diameter_mm, '0.2z')}mm±{format_scalar(self.option_margin, '.0%')}",
            space="image",
            align="center",
        )

        # Draw detected fiducials
        for n, fiducial in enumerate(self.fiducials):
            l_n = f"{n}: " if len(self.fiducials) > 1 else ""
            ann.draw_circle_marker(*fiducial.camera, space="camera", label=f"{l_n}{fiducial.camera:0.2z:ds} mm")

        return ann


def detect_fiducials(
    image: VisionImage,
    *,
    diameter_mm: float = 1,
    margin: float = 0.25,
    light_sensitivity: float = 0.5,
) -> FiducialDetectionResult:
    """Detects fiducials (or fiducial-like objects) in the given image."""
    preprocess_image(
        image,
        threshold_distribution=1.0 - (light_sensitivity * 0.2),
        crop_size="square",
    )

    image.timeline.add_checkpoint(label="preprocessed")

    radius_px = image.camera_pose.mm_to_px(diameter_mm / 2)
    min_radius_px = radius_px * (1 - margin / 2)
    max_radius_px = radius_px * (1 + margin / 2)

    circle_results = find_nested_circles(
        image,
        blur_ksize=19,
        canny_aperture_size=5,
        min_radius=min_radius_px,
        max_radius=max_radius_px,
        canny_high_threshold=200,
    )

    # Grab the smallest circle in each group
    smallest_circles = [group[-1] for group in circle_results.groups]

    # Sort fiducials by which are closest to the image center
    sorted_circles = sort_circles_by_distance_from_point_closest_first(smallest_circles, image.camera_pose.image_center)

    # Apply the camera pose to transform image space circles into the world and camera space fiducials.
    fiducials = [
        CameraPosedValue[Circle].create_from_image_space(Circle(c), camera_pose=image.camera_pose)
        for c in sorted_circles
    ]

    return FiducialDetectionResult(
        image=image,
        fiducials=fiducials,
        circles=circle_results,
        option_diameter_mm=diameter_mm,
        option_margin=margin,
        min_radius_px=min_radius_px,
        nom_radius_px=radius_px,
        max_radius_px=max_radius_px,
    )


def _main():
    parser = argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--out", "-o", type=Path, default=Path("results.png"))
    parser.add_argument("--diameter-mm", type=float, default=1)
    parser.add_argument("--margin", type=float, default=0.25)
    parser.add_argument("--light-sensitivity", type=float, default=0.5)
    parser.add_argument("--pixels-per-mm", type=float, default=74.73)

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

    result = detect_fiducials(
        source,
        diameter_mm=args.diameter_mm,
        margin=args.margin,
        light_sensitivity=args.light_sensitivity,
    )

    print(result)

    source.timeline.create_chart().save(args.out)


if __name__ == "__main__":
    _main()
