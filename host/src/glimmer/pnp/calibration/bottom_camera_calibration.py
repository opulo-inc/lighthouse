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
from typing import Protocol

import loglady

from glimmer.common import logging
from glimmer.common.geometry import CameraPose, Vec2
from glimmer.common.geometry.matrix3 import Matrix3
from glimmer.pnp.errors import NotCalibratedError
from glimmer.pnp.nozzle_seeker import create_nozzle_seeker
from glimmer.pnp.vision import nozzle_detection
from glimmer.pnp.visual_seeker import VisualSeekResult
from glimmer.vision import VisionImage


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

    def save_camera_calibration(self, calibration: CameraCalibration) -> None:
        """Saves calibration for the **bottom** camera."""
        ...


@dataclass(kw_only=True, slots=True, frozen=True)
class CameraCalibration:
    matrix: Matrix3
    image_size: tuple[int, int]
    position: Vec2
    pixels_per_mm: float
    flip_y: bool


@dataclass(kw_only=True, slots=True)
class BottomCameraCalibrator:
    IRobot = IRobot

    robot: IRobot
    nozzle_detector: nozzle_detection.NozzleDetectionFn = field(default_factory=nozzle_detection.NozzleDetector)
    seek_iterations: int = 3
    pattern_size: float = 1

    measured_camera_position: Vec2 | None = field(default=None, init=False)
    calculated_pose: CameraPose | None = field(default=None, init=False)
    initial_seek_result: VisualSeekResult | None = field(default=None, init=False)
    pattern_results: list[nozzle_detection.NozzleDetectionResult] = field(default_factory=list, init=False)

    _image_size: tuple[int, int] = field(default=(0, 0), init=False)
    _world_positions: list[Vec2] = field(default_factory=list, init=False)
    _image_positions: list[Vec2] = field(default_factory=list, init=False)
    _log: loglady.Logger = field(default_factory=lambda: logging.bind(prefix="bottom-camera-calibration"), init=False)

    def step_1_seek_nozzle_to_camera_center(self):
        seeker = create_nozzle_seeker(
            move_fn=self.robot.move,
            capture_image_fn=self.robot.capture_image,
            detection_fn=self.nozzle_detector,
        )

        starting_position = self.robot.camera_position()

        self._log.info(f"finding bottom camera center using nozzle starting at {starting_position:0.3z:s}")

        self.initial_seek_result = seeker.seek(
            starting_position=starting_position,
            iterations=self.seek_iterations,
        )

        self.measured_camera_position = self.initial_seek_result.final_position

        self._log.success(f"found bottom camera center at {self.measured_camera_position:0.3z:s}")

        return self.measured_camera_position

    def step_2_measure_camera_transform(self):
        self._log.info("measuring bottom camera transform using nozzle...")
        self.step_2a_take_calibration_images()
        self.step_2b_calculate_camera_matrix()
        self.step_2c_move_to_camera_center()

    def step_2a_take_calibration_images(self):
        if self.measured_camera_position is None:
            msg = "camera position not measured"
            raise NotCalibratedError(msg)

        coords = [self.measured_camera_position + offset for offset in _generate_diamond_pattern(self.pattern_size)]

        self._image_positions = []
        self._world_positions = []

        self._log.info(f"taking {len(coords)} measurements...")

        for xy in coords:
            self.robot.move(*xy)

            image = self.robot.capture_image()
            self._image_size = (image.width, image.height)
            image_center = Vec2(self._image_size).scale(0.5)
            result = self.nozzle_detector(image)

            # HACK: Somewhat- perhaps there's a cleaner way to do this.
            # Unlike most cases of nozzle detection, we actually need the pixel result here. Since the image can be
            # cropped during detection, the image.xy will point to the cropped center instead of the original center.
            # This accounts for that.
            relative_xy_px = result.tip.image.xy - result.image.camera_pose.image_center
            adjusted_xy_px = image_center + relative_xy_px

            self.pattern_results.append(result)
            self._image_positions.append(adjusted_xy_px)
            self._world_positions.append(xy)

        self._log.success("finished taking measurements")

    def step_2b_calculate_camera_matrix(self) -> CameraPose:
        self.calculated_pose = CameraPose.create_from_corresponding_points(
            world_points=self._world_positions,
            image_points=self._image_positions,
            image_size=self._image_size,
        )

        self._log.success(
            "measured bottom camera transform",
            measured_position=self.measured_camera_position,
            calculated_position=self.calculated_pose.position,
            pxmm=self.calculated_pose.pixels_per_mm,
            pose=self.calculated_pose,
        )

        return self.calculated_pose

    def step_2c_move_to_camera_center(self):
        if self.calculated_pose is None:
            msg = "camera pose not calculated yet"
            raise NotCalibratedError(msg)

        self.robot.move(*self.calculated_pose.position)

        self._log.info("moved nozzle over bottom camera")

    def calculated_calibration(self) -> CameraCalibration:
        if self.calculated_pose is None or self.measured_camera_position is None:
            msg = "camera pose not calculated yet"
            raise NotCalibratedError(msg)

        return CameraCalibration(
            matrix=self.calculated_pose.camera.forward,
            image_size=self.calculated_pose.image_size,
            position=self.measured_camera_position,
            pixels_per_mm=self.calculated_pose.pixels_per_mm,
            flip_y=True,
        )

    def step_3_apply_results(self):
        calibration = self.calculated_calibration()
        self.robot.save_camera_calibration(calibration)
        self._log.success("saved bottom camera calibration", calibration=calibration)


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
