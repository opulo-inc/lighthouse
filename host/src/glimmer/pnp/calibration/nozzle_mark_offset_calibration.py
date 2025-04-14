# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


"""
Helpers for semi-automated nozzle offset calibration.

This method measures the true offset of the nozzle from the top camera by having the nozzle make a mark and then
measuring it with the top camera. This method is used to find the true position of the bottom camera and differs from
the method in `nozzle_offset_calibration` as that method depends on already knowing the bottom camera's location.

This requires:

1. A rough nozzle offset to start with, within 5mm or so of the true offset.
2. An ink stamp pad, like one used for fingerprinting.
3. Masking tape.
4. The N045 nozzle tip.

To perform this calibration:

1. Make sure the nozzle has the N045 tip.
2. Home the machine and visually calibrate its X/Y axes.
3. Call `step_1_move_nozzle_above_mark_position()`.
4. Apply at least two stacked pieces of masking tape on top of the mark position.
5. Manually apply a small amount of ink to the nozzle.
6. Call `step_2_make_and_measure_mark()`.
7. Visually confirm that the camera is centered on the mark.
8. Call `step_3_apply_results()`.
9. Remove the tape and optionally call `step_4_move_nozzle_to_homing_fiducial()`.

"""

from typing import Protocol

from glimmer.common import logging
from glimmer.common.geometry import Vec2D, Vec3D
from glimmer.pnp.errors import NotCalibratedError, PickAndPlaceError
from glimmer.pnp.vision.nozzle_mark_detection import detect_nozzle_marks
from glimmer.pnp.vision.result import raise_if_failure
from glimmer.pnp.visual_seeker import VisualSeeker
from glimmer.vision import VisionImage


class IRobot(Protocol):
    def default_nozzle_mark_position(self) -> Vec3D: ...
    def nozzle_offset(self) -> Vec2D: ...

    def move_camera(self, x: float, y: float) -> None:
        """Moves the **top** camera."""
        ...

    def move(self, x: float, y: float) -> None:
        """Moves the **nozzle**, assuming that safe z will be automatically applied."""
        ...

    def move_z(self, z: float) -> None:
        """Moves the **nozzle**'s height."""
        ...

    def move_safe_z(self) -> None:
        """Explicitly moves the nozzle to safe z."""
        ...

    def move_nozzle_to_homing_fiducial(self) -> None:
        """Moves the nozzle to the homing fiducial."""
        ...

    def capture_image(self) -> VisionImage:
        """Captures an image from the **top** camera."""
        ...

    def save_nozzle_offset(self, offset: Vec2D) -> None:
        """Saves the nozzle's offset from the head."""
        ...


class NozzleMarkOffsetCalibrator:
    IRobot = IRobot

    def __init__(self, robot: IRobot, mark_position: Vec3D | None = None, *, save_vision_timelines: bool = True):
        super().__init__()
        self.robot = robot
        self.initial_nozzle_offset = robot.nozzle_offset()
        self.measured_mark_offset = None
        self.measured_nozzle_offset = None
        self.save_vision_timelines = save_vision_timelines

        if mark_position is None:
            mark_position = robot.default_nozzle_mark_position()

        self.mark_position = mark_position

        self._log = logging.bind(prefix="nozzle-mark-offset-calibration")

    def step_1_move_nozzle_above_mark_position(self):
        if self.initial_nozzle_offset == Vec2D(0, 0):
            msg = "nozzle must have a rough, initial offset"
            raise NotCalibratedError(msg)

        self._log.info(f"moving nozzle over mark position {self.mark_position.xy:0.2z:s}...")

        self.robot.move(*self.mark_position.xy)

        self._log.success("moved nozzle over mark position, apply ink and resume")

    def step_2_make_and_measure_mark(self):
        self.step_2a_make_mark()
        self.step_2b_measure_mark()

    def step_2a_make_mark(self):
        self._log.debug(f"making mark at z={self.mark_position.z}...")
        self.robot.move(*self.mark_position.xy)
        self.robot.move_z(self.mark_position.z)
        self.robot.move_safe_z()
        self._log.success("finished making mark")

    def step_2b_measure_mark(self):
        def measure_fn(image: VisionImage) -> Vec2D:
            return self.measure_mark(image)

        seeker = VisualSeeker(
            move_fn=self.robot.move_camera,
            capture_image_fn=self.robot.capture_image,
            measure_fn=measure_fn,
        )
        result = seeker.seek(
            starting_position=self.mark_position.xy,
            iterations=3,
        )

        result = raise_if_failure(
            result,
            PickAndPlaceError("could not find nozzle mark"),
        )

        self.measured_mark_offset = result.cumulative_offset
        self.measured_nozzle_offset = self.initial_nozzle_offset + self.measured_mark_offset

        self._log.success(
            f"measured mark, new nozzle offset={self.measured_nozzle_offset:0.3z:s}",
        )

        return self.measured_nozzle_offset

    def measure_mark(self, image: VisionImage) -> Vec2D:
        mark_diameter = 1.0

        result = detect_nozzle_marks(image, diameter_mm=mark_diameter)

        if self.save_vision_timelines:
            result.create_timeline_chart().save("nozzle-mark.png")

        result = raise_if_failure(
            result,
            PickAndPlaceError("could not find nozzle mark"),
        )

        self._log.debug(f"found {len(result.marks)} marks")

        return result.marks[0].camera.xy

    def step_3_apply_results(self):
        if self.measured_nozzle_offset is None:
            msg = "must measure the nozzle mark first"
            raise NotCalibratedError(msg)

        self.robot.save_nozzle_offset(self.measured_nozzle_offset)
        self._log.success("applied nozzle offset")

    def step_4_move_nozzle_to_homing_fiducial(self):
        self.robot.move_nozzle_to_homing_fiducial()
        self._log.success("moved nozzle over homing fiducial")


def _main():
    """Leash-based program to test out this calibration"""
    from glimmer.leash import Lumen
    from glimmer.pnp.pnp_calibration_robots import NozzleMarkOffsetCalibrationRobot

    lumen = Lumen()
    pnp = lumen.pnp
    robot = NozzleMarkOffsetCalibrationRobot(pnp, nozzle="left")
    cal = NozzleMarkOffsetCalibrator(robot)

    with lumen:
        input("make sure machine is safe to home, then press enter to continue")

        pnp.calibrate_xy()

        cal.step_1_move_nozzle_above_mark_position()

        input("ink nozzle and press enter to continue")

        cal.step_2_make_and_measure_mark()

        input("check nozzle-mark.png and verify the camera is centered over mark and press enter to continue")

        cal.step_3_apply_results()

        input("remove tape!")

        cal.step_4_move_nozzle_to_homing_fiducial()

        input("nozzle should be over homing fiducial now, press enter to move it back to safe z")

        pnp.move_safe_z()


if __name__ == "__main__":
    _main()
