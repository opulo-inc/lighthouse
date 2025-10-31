# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Helpers for automated bottom camera calibration.

This calibration uses the nozzle to do a series of measurements in camera space and so requires an accurate nozzle
offset to work well. The nozzle offset can be calibrated using `nozzle_mark_offset_calibration` (not
`nozzle_offset_calibration`, as that requires the camera position to work properly).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from math import sqrt
from typing import Protocol

import loglady
import numpy as np

from glimmer.common import format_units, logging
from glimmer.common.canvas2d import IImageBitmap
from glimmer.common.geometry import Angle, CameraPose, Vec2
from glimmer.pnp.errors import NotCalibratedError
from glimmer.pnp.nozzle_seeker import create_nozzle_seeker
from glimmer.pnp.vision import nozzle_detection
from glimmer.pnp.visual_seeker import VisualSeekResult
from glimmer.vision import VisionImage
from glimmer.vision.annotation import Annotator


class IRobot(Protocol):
    def camera_position(self) -> Vec2:
        """Returns the **bottom** camera's position"""
        ...

    def move(self, x: float, y: float) -> None:
        """Moves the **nozzle**. Assumes that Z will be set to the focal Z plane for the bottom camera."""
        ...

    def capture_image(self) -> VisionImage:
        """Captures an image from the **bottom** camera."""
        ...

    def save_camera_calibration(self, calibration: CameraCalibrationResult) -> None:
        """Saves calibration for the **bottom** camera."""
        ...


@dataclass(kw_only=True, slots=True, frozen=True)
class CameraCalibrationResult:
    pose: CameraPose

    image: VisionImage = field(repr=False)
    pattern_size: float = field(repr=False)

    initial_seek: VisualSeekResult = field(repr=False)
    pattern_results: list[nozzle_detection.NozzleDetectionResult] = field(repr=False)

    image_positions: list[Vec2] = field(repr=False)
    world_positions: list[Vec2] = field(repr=False)

    # NOTE: This differs from `pose` since `pose` uses the measured camera position obtained via visual seeking, whereas
    # this uses a calculated position based on pose estimation. The former is usually better.
    calculated_pose: CameraPose = field(repr=False)

    @property
    def origin_offset(self) -> Vec2:
        """The difference between the measured camera center and the calculated camera center in mm"""
        return self.pose.position - self.calculated_pose.position

    @property
    def origin_error(self) -> float:
        """The ratio of `|origin_offset| / resolution`"""
        return self.origin_offset.magnitude() / self.resolution

    @property
    def reprojection_error(self) -> float:
        world = np.array(self.world_positions, dtype=float)
        reproj = np.array(self.reprojected_positions, dtype=float)
        delta = np.subtract(world, reproj)
        dist = np.linalg.norm(delta, ord=2, axis=-1)
        total = np.sum(dist)
        return float(total)

    @property
    def reprojected_positions(self) -> list[Vec2]:
        return [self.pose.image_to_world(pos) for pos in self.image_positions]

    @property
    def resolution(self) -> float:
        """The maximum possible linear resolution in mm per pixel"""
        return 1 / self.pose.pixels_per_mm

    @property
    def similarity_score(self):
        m3 = self.pose.camera.forward
        # TODO: This is pretty inefficient, but is rarely used, so meh. If you wanted to do better you could modify
        # Matrix3 to return a similarity score.
        n = 0
        for n in range(10):
            if not m3.is_similarity(pow(10, -n)):
                break
        return n / 9

    @property
    def rotation(self) -> Angle:
        m3 = self.pose.camera.forward
        return m3.map_direction(Angle(degrees=0))

    @property
    def annotated_image(self) -> IImageBitmap:
        return self._create_annotation().to_image()

    def _create_annotation(self):
        ann = Annotator(self.image, camera_pose=self.pose)
        ann.darken(0.5)

        zoom_space = ann.zoom_px(scale=5)
        ann.draw_crosshairs(ann.width / 2, ann.height / 2, space="image", color="#f00")
        ann.draw_camera_pose()
        ann.draw_camera_scale_ruler()

        # Info
        ann.draw_label(
            10,
            60,
            (
                f"pixels_per_mm={self.pose.pixels_per_mm:0.1f}\n"
                f"origin_offset={self.origin_offset:0.3z:sh} mm\n"
                f"origin_error={self.origin_error:0.1%}\n"
                f"reprojection_error={format_units.mm(self.reprojection_error)}\n"
                f"similarity_score={self.similarity_score:0.0%}\n"
                f"rotation={self.rotation::sh}"
            ),
        )

        ann.draw_label(ann.width - 10, 10 + 16 * 0, "pattern", align="right", color="#0ff")
        ann.draw_label(ann.width - 10, 10 + 16 * 1, "measured", align="right", color="#ff0")
        ann.draw_label(ann.width - 10, 10 + 16 * 2, "center", align="right", color="#f0f")

        # Draw expected positions
        for ring in (0.5, sqrt(2) / 2, 1):
            ann.draw_circle(
                0,
                0,
                self.pattern_size * ring,
                space="camera",
                thickness=1.5,
                stroke_color="#0ff",
            )

        for n, pos in enumerate(_generate_diamond_pattern(size=self.pattern_size)):
            ann.draw_circle(
                *pos,
                radius=0.05,
                space="camera",
                stroke_color="#0ff",
                fill_color="#000",
                thickness=1,
            )
            ann.draw_crosshairs(
                *pos,
                radius=0.02,
                space="camera",
                stroke_color="#0ff",
                thickness=1.5,
            )
            ann.draw_label(
                *pos + Vec2(0.03, -0.03),
                text=f"{n}",
                space="camera",
                color="#0ff",
            )

        # Draw the measured camera center
        ann.draw_crosshairs(
            *self.pose.position,
            radius=0.2,
            space="world",
            direction=45,
            stroke_color="#f0f",
        )

        # Draw measured nozzle positions in image space
        for pos in self.image_positions:
            ann.draw_crosshairs(
                *pos,
                radius=1.5,
                direction=45,
                space=zoom_space,
                stroke_color="#ff0",
                thickness=1.5,
            )

        # Draw nozzle detections in detail
        size = 50
        spacing = 10
        count = len(self.image_positions)
        total_width = size * count + spacing * (count - 1)
        dwg = ann.drawing
        dwg.context.translate(ann.width / 2 - total_width / 2 + size / 2, size)

        for n, camera_pos in enumerate(_generate_diamond_pattern(size=self.pattern_size)):
            measured = self.image_positions[n]
            expected = self.pose.camera_to_image(camera_pos)

            diff = (measured - expected).scale(size / 4)

            ann.draw_circle(0, 0, size / 2, space="image", fill_color="#000")
            ann.draw_crosshairs(0, 0, radius=size / 2, space="image", stroke_color="last", thickness=1.5)
            ann.draw_label(0, size / 2, text=f"{n}", space="image", color="last", align="center")
            ann.draw_crosshairs(
                diff.x,
                diff.y,
                radius=size / 6,
                direction=45,
                space="image",
                stroke_color="last",
                outline_color="#000",
                outline_thickness=1,
            )
            dwg.context.translate(size + 10, 0)

        return ann


@dataclass(kw_only=True, slots=True)
class BottomCameraCalibrator:
    IRobot = IRobot

    robot: IRobot = field(repr=False)
    nozzle_detector: nozzle_detection.NozzleDetectionFn = field(
        default_factory=nozzle_detection.NozzleDetector, repr=False
    )
    seek_iterations: int = 6
    pattern_size: float = 1

    result: CameraCalibrationResult | None = field(init=False, default=None, repr=False)

    pose: CameraPose | None = field(default=None, init=False)
    calculated_pose: CameraPose | None = field(default=None, init=False)
    initial_seek_result: VisualSeekResult | None = field(default=None, init=False, repr=False)
    pattern_results: list[nozzle_detection.NozzleDetectionResult] = field(default_factory=list, init=False, repr=False)
    final_image: VisionImage | None = field(default=None, init=False, repr=False)

    _image_size: tuple[int, int] = field(default=(0, 0), init=False, repr=False)
    _world_positions: list[Vec2] = field(default_factory=list, init=False, repr=False)
    _image_positions: list[Vec2] = field(default_factory=list, init=False, repr=False)
    _log: loglady.Logger = field(
        default_factory=lambda: logging.bind(prefix="bottom-camera-calibration"), init=False, repr=False
    )

    @property
    def camera_position(self) -> Vec2 | None:
        if self.initial_seek_result is None:
            return None
        return self.initial_seek_result.final_position

    def step_1_seek_nozzle_to_camera_center(self) -> VisualSeekResult:
        seeker = create_nozzle_seeker(
            move_fn=self.robot.move,
            capture_image_fn=self.robot.capture_image,
            detection_fn=self.nozzle_detector,
        )

        starting_position = self.robot.camera_position()

        self._log.info("finding bottom camera center", starting_position=starting_position)

        self.initial_seek_result = seeker.seek(
            starting_position=starting_position,
            iterations=self.seek_iterations,
            tolerance=0.001,
        )

        self._log.success("found bottom camera center", position=self.camera_position)

        return self.initial_seek_result

    def step_2_measure_camera_transform(self) -> CameraCalibrationResult:
        self._log.info("measuring bottom camera transform using nozzle...")

        self.step_2a_take_calibration_images()
        self.step_2b_calculate_camera_pose()

        assert self.result is not None
        return self.result

    def step_2a_take_calibration_images(self):
        if self.camera_position is None:
            msg = "camera position not measured"
            raise NotCalibratedError(msg)

        coords = [self.camera_position + offset for offset in _generate_diamond_pattern(self.pattern_size)]

        self._image_positions = []
        self._world_positions = []

        self._log.info(f"taking {len(coords)} measurements...")

        for n, xy in enumerate(coords, start=1):
            self._log.debug("taking measurement...", n=n, xy=xy)
            self.robot.move(*xy)

            image = self.robot.capture_image()
            self._image_size = (image.width, image.height)

            # NOTE: Unlike most cases of nozzle detection, we actually need the pixel result here. Since the image can
            # be cropped during detection, the image.xy will point to the cropped center instead of the original center.
            # By using a passthrough pose, we can get the uncropped image.xy via world.xy.
            # TODO: It might be worth considering adding an explicit way to deal with crop space.
            image.camera_pose = CameraPose.create_passthrough(image_size=(image.width, image.height))

            result = self.nozzle_detector(image)

            image_xy = result.tip.world.xy

            self._log.info("measured tip", n=n, xy=xy, px=image_xy)

            self.pattern_results.append(result)
            self._image_positions.append(image_xy)
            self._world_positions.append(xy)

        # Move the nozzle back to camera center and take one final picture to be used for result annotation
        self._log.info("moving back to camera and taking final image...")
        self.robot.move(*self.camera_position)
        self.final_image = self.robot.capture_image()

        self._log.success("finished taking measurements")

    def step_2b_calculate_camera_pose(self):
        assert self.initial_seek_result is not None
        assert self.camera_position is not None
        assert self.final_image is not None

        self.calculated_pose = CameraPose.create_from_corresponding_points(
            world_points=self._world_positions,
            image_points=self._image_positions,
            image_size=self._image_size,
        )

        self.pose = self.calculated_pose.with_position(self.camera_position)

        self.result = CameraCalibrationResult(
            image=self.final_image,
            pose=self.pose,
            calculated_pose=self.calculated_pose,
            pattern_size=self.pattern_size,
            initial_seek=self.initial_seek_result,
            pattern_results=self.pattern_results,
            image_positions=self._image_positions,
            world_positions=self._world_positions,
        )

        self._log.success(
            "measured bottom camera transform",
            pixels_per_mm=self.calculated_pose.pixels_per_mm,
            pose=self.calculated_pose,
        )

        return self.result

    def step_3_apply_results(self) -> CameraCalibrationResult:
        assert self.result is not None
        self.robot.save_camera_calibration(self.result)
        self._log.success("saved bottom camera calibration", result=self.result)
        return self.result


def _generate_diamond_pattern(size: float = 1):
    return (
        Vec2(x * size, y * size)
        for x, y in (
            # A diamond-like pattern:
            #      *                0
            #    * * *            1 2 3
            #  * * * * *        4 5 6 7 8
            #    * * *            9 a b
            #      *                c
            # first row
            (+0, +1),
            # second row
            (-0.5, +0.5),
            (+0, +0.5),
            (+0.5, +0.5),
            # third row
            (-1, +0),
            (-0.5, +0),
            (+0, +0),
            (+0.5, +0),
            (+1, +0),
            # forth row
            (-0.5, -0.5),
            (+0, -0.5),
            (+0.5, -0.5),
            # fifth row
            (+0, -1),
        )
    )


def _main():
    """Leash-based program to test out this calibration"""
    # ruff: noqa: PLC0415
    from glimmer.leash import Lumen
    from glimmer.pnp._pnp_robots import BottomCameraCalibrationRobot

    lumen = Lumen()
    pnp = lumen.pnp
    robot = BottomCameraCalibrationRobot(pnp, "left")
    cal = BottomCameraCalibrator(robot=robot)

    with lumen:
        input("make sure machine is safe to home, then press enter to continue")

        pnp.calibrate_xy()
        cal.step_1_seek_nozzle_to_camera_center()
        cal.step_2_measure_camera_transform()
        cal.step_3_apply_results()

        print("done!")


if __name__ == "__main__":
    _main()
