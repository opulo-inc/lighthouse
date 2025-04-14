# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Helpers for automated nozzle offset calibration.

This calibration uses the bottom camera to do a fully automated calibration of the nozzle's offset. This **requires**
an accurate bottom camera location which can be obtained using `bottom_camera_calibration`. The general idea is to seek
the nozzle to the center of the the bottom camera's view and compute the difference between the nozzle position and
bottom camera position.
"""

from typing import Protocol

from glimmer.common import logging
from glimmer.common.geometry import Vec2D
from glimmer.pnp.errors import NotCalibratedError, NotHomedError, NotXYCalibratedError, PickAndPlaceError
from glimmer.pnp.vision import nozzle_detection
from glimmer.pnp.vision.result import raise_if_failure
from glimmer.pnp.visual_seek import VisualSeeker
from glimmer.vision import VisionImage


class IRobot(Protocol):
    def is_homed(self) -> bool: ...
    def is_xy_calibrated(self) -> bool: ...
    def head_position(self) -> Vec2D: ...
    def bottom_camera_position(self) -> Vec2D: ...
    def move(self, x: float, y: float) -> None: ...
    def move_nozzle_to_homing_fiducial(self) -> None: ...
    def capture_image(self) -> VisionImage: ...
    def save_nozzle_offset(self, offset: Vec2D) -> None: ...


class NozzleOffsetCalibrator:
    IRobot = IRobot

    def __init__(
        self,
        robot: IRobot,
        *,
        seek_iterations: int = 3,
        save_vision_timelines: bool = True,
    ):
        super().__init__()
        self.robot = robot
        self.seek_iterations = seek_iterations
        self.save_vision_timelines = save_vision_timelines

        self.measured_nozzle_position = None
        self.measured_nozzle_offset = None

        self._log = logging.bind(prefix="nozzle-offset-calibration")

    def step_0_check_state(self):
        if not self.robot.is_homed():
            raise NotHomedError()
        if not self.robot.is_xy_calibrated():
            raise NotXYCalibratedError()

    def step_1_seek_nozzle_to_camera_center(self):
        self.step_0_check_state()

        # TODO: Consolidate this with bottom_camera_calibration into something like `create_nozzle_seeker`

        def measure_fn(image: VisionImage) -> Vec2D:
            tip = self.measure_nozzle(image, save_as="nozzle-offset-calibration.png")
            offset = tip.camera.xy
            # NOTE: Offset must be negated here since the nozzle is moving within the camera's frame instead
            # of the other way around.
            return -offset

        seeker = VisualSeeker(
            move_fn=self.robot.move,
            capture_image_fn=self.robot.capture_image,
            measure_fn=measure_fn,
        )

        self._log.info("finding nozzle offset...")

        starting_position = self.robot.bottom_camera_position()
        result = seeker.seek(
            starting_position=starting_position,
            iterations=self.seek_iterations,
        )

        result = raise_if_failure(
            result,
            PickAndPlaceError("could not find nozzle in camera viewport"),
        )

        self.measured_nozzle_position = self.robot.bottom_camera_position() + result.measured_offset
        self.measured_nozzle_offset = self.measured_nozzle_position - self.robot.head_position()

        self._log.success(
            f"nozzle located at {self.measured_nozzle_position:0.3z:s} with a total offset of {self.measured_nozzle_offset:0.3z:s}",
        )

        return self.measured_nozzle_position

    def measure_nozzle(self, image: VisionImage, save_as: str):
        result = nozzle_detection.detect_nozzle(
            image,
        )

        if self.save_vision_timelines:
            result.create_timeline_chart().save(save_as)

        result = raise_if_failure(result, PickAndPlaceError("Nozzle not found"))

        self._log.debug(f"found nozzle at {result.tip.camera:0.3z:sh}")

        return result.tip

    def step_2_apply_results(self):
        if self.measured_nozzle_position is None or self.measured_nozzle_offset is None:
            msg = "nozzle not measured"
            raise NotCalibratedError(msg)

        self.robot.save_nozzle_offset(self.measured_nozzle_offset)

        self._log.success("applied nozzle offset")

    def step_3_move_nozzle_to_homing_fiducial(self):
        self.robot.move_nozzle_to_homing_fiducial()
        self._log.success("moved nozzle over homing fiducial")


def _main():
    """Leash-based program to test out this calibration"""
    from glimmer.leash import Lumen
    from glimmer.pnp.pnp_calibration_robots import NozzleOffsetCalibrationRobot

    lumen = Lumen()
    pnp = lumen.pnp
    robot = NozzleOffsetCalibrationRobot(pnp, nozzle="left")
    cal = NozzleOffsetCalibrator(robot)

    with lumen:
        input("make sure machine is safe to home, then press enter to continue")

        pnp.calibrate_xy()

        cal.step_1_seek_nozzle_to_camera_center()
        cal.step_2_apply_results()

        print("done!")


if __name__ == "__main__":
    _main()
