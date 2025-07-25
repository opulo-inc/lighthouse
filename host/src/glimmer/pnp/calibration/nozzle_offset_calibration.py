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
from glimmer.common.geometry import Vec2
from glimmer.pnp.errors import NotCalibratedError
from glimmer.pnp.nozzle_seeker import create_nozzle_seeker
from glimmer.pnp.vision import nozzle_detection
from glimmer.pnp.visual_seeker import VisualSeekResult
from glimmer.vision import VisionImage


class IRobot(Protocol):
    def head_position(self) -> Vec2: ...

    def camera_position(self) -> Vec2:
        """Returns the **bottom** camera's position"""
        ...

    def initial_nozzle_offset(self) -> Vec2:
        """Returns the **initial**, rough nozzle offset."""
        ...

    def move(self, x: float, y: float) -> None:
        """Moves the **head**, assuming that safe z will be automatically applied."""
        ...

    def rotate(self, a: float) -> None:
        """Rotates the nozzle."""
        ...

    def move_nozzle_to_homing_fiducial(self) -> None:
        """Moves the nozzle to the homing fiducial."""
        ...

    def capture_image(self) -> VisionImage:
        """Captures an image from the **bottom** camera."""
        ...

    def save_nozzle_offset(self, offset: Vec2) -> None:
        """Saves the nozzle's offset from the head."""
        ...


class NozzleOffsetCalibrator:
    IRobot = IRobot

    def __init__(
        self,
        robot: IRobot,
        *,
        nozzle_detector: nozzle_detection.NozzleDetectionFn | None = None,
        seek_iterations: int = 3,
    ):
        super().__init__()
        self.robot = robot
        self.nozzle_detector = nozzle_detector if nozzle_detector is not None else nozzle_detection.NozzleDetector()
        self.seek_iterations = seek_iterations

        self.measured_nozzle_offset = None

        self._seek_result: VisualSeekResult | None

        self._log = logging.bind(prefix="nozzle-offset-calibration")

    @property
    def result(self) -> VisualSeekResult:
        assert self._seek_result is not None, "must have run calibration before calling result()"
        return self._seek_result

    def step_1_clear_rotational_motion(self):
        # Move the nozzle through its whole range of motion (-180° to 180°) to work out any issues with the pneumatic
        # lines causing step skipping, then reset its rotation to 0°.
        self.robot.rotate(180)
        self.robot.rotate(180)
        self.robot.rotate(0)

    def step_2_seek_nozzle_to_camera_center(self):
        seeker = create_nozzle_seeker(
            move_fn=self.robot.move,
            capture_image_fn=self.robot.capture_image,
            detection_fn=self.nozzle_detector,
        )

        self._log.info("finding nozzle offset...")

        rough_offset = self.robot.initial_nozzle_offset()
        camera_position = self.robot.camera_position()

        starting_position = camera_position - rough_offset
        result = seeker.seek(
            starting_position=starting_position,
            iterations=self.seek_iterations,
        )

        self._seek_result = result

        # With the nozzle now centered in the camera's view, the nozzle offset is the difference between the camera's
        # position and the robot's head position.
        self.measured_nozzle_offset = self.robot.camera_position() - self.robot.head_position()

        self._log.success(
            f"nozzle offset measured as {self.measured_nozzle_offset:0.3z:s}",
        )

        return self.measured_nozzle_offset

    def step_3_apply_results(self):
        if self.measured_nozzle_offset is None:
            msg = "nozzle not measured"
            raise NotCalibratedError(msg)

        self.robot.save_nozzle_offset(self.measured_nozzle_offset)

        self._log.success("applied nozzle offset")

    def step_4_move_nozzle_to_homing_fiducial(self):
        self.robot.move_nozzle_to_homing_fiducial()
        self._log.success("moved nozzle over homing fiducial")


def _main():
    """Leash-based program to test out this calibration"""
    # ruff: noqa: PLC0415
    from glimmer.leash import Lumen
    from glimmer.pnp._pnp_robots import NozzleOffsetCalibrationRobot

    lumen = Lumen()
    pnp = lumen.pnp
    robot = NozzleOffsetCalibrationRobot(pnp, nozzle="left")
    cal = NozzleOffsetCalibrator(robot)

    with lumen:
        input("make sure machine is safe to home, then press enter to continue")

        pnp.calibrate_xy()

        cal.step_1_clear_rotational_motion()
        cal.step_2_seek_nozzle_to_camera_center()
        cal.step_3_apply_results()

        print("done!")


if __name__ == "__main__":
    _main()
