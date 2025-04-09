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

from glimmer.common import logging
from glimmer.common.geometry import Vec2D, Vec3D
from glimmer.pnp.errors import NotCalibratedError, PickAndPlaceError
from glimmer.pnp.pnp import PickAndPlace
from glimmer.pnp.vision.nozzle_detection import NozzleDetectionResult
from glimmer.pnp.vision.nozzle_mark_detection import NozzleMarkDetectionFailure, detect_nozzle_marks
from glimmer.pnp.visual_seek import VisualSeeker, VisualSeekFailure
from glimmer.vision import VisionImage


class NozzleMarkOffsetCalibration:
    def __init__(self, pnp: PickAndPlace, nozzle: str, mark_position: Vec3D | None = None):
        super().__init__()
        self.pnp = pnp
        self.nozzle = nozzle
        self.initial_nozzle_offset = pnp.settings.nozzles[self.nozzle].offset
        self.measured_nozzle_offset = None

        if mark_position is None:
            mark_position = Vec3D(*self.pnp.settings.homing_fiducial_position, self.pnp.settings.workplane_z)

        self.mark_position = mark_position

        self._log = logging.bind(prefix="nozzle-mark-offset-calibration")

    def step_0_check_state(self):
        if not self.pnp.state().xy_calibrated:
            msg = "must be homed and x/y calibrated"
            raise NotCalibratedError(msg)

        if self.initial_nozzle_offset == Vec2D(0, 0):
            msg = "nozzle must have a rough, initial offset"
            raise NotCalibratedError(msg)

    def step_1_move_nozzle_above_mark_position(self):
        self.step_0_check_state()

        self.pnp.move_nozzle_xy(self.nozzle, *self.mark_position.xy, safe_z=True)
        self._log.success(f"moved {self.nozzle} nozzle over mark position, apply ink and call next step to continue")

    def step_2_make_and_measure_mark(self):
        self.step_2a_make_mark()
        self.step_2b_measure_mark()

    def step_2a_make_mark(self):
        self._log.debug("making mark using {self.nozzle} nozzle...", position=self.mark_position)
        self.pnp.move_nozzle_xy(self.nozzle, *self.mark_position.xy, safe_z=True)
        self.pnp.move_nozzle_z(self.nozzle, z=self.mark_position.z)
        self.pnp.move_safe_z()
        self._log.success(f"made mark using {self.nozzle} nozzle")

    def step_2b_measure_mark(self):
        def move_fn(x, y):
            self.pnp.move_xy(x, y, safe_z=True)

        def snapshot_fn() -> VisionImage:
            return self.pnp.take_snapshot("top")

        def measure_fn(image: VisionImage) -> Vec2D:
            return self.measure_mark(image)

        seeker = VisualSeeker(move_fn=move_fn, snapshot_fn=snapshot_fn, measure_fn=measure_fn)
        result = seeker.seek(starting_position=self.mark_position.xy, iterations=3)

        if isinstance(result, VisualSeekFailure):
            msg = "couldn't find nozzle mark"
            raise PickAndPlaceError(msg)

        self.measured_nozzle_offset = self.initial_nozzle_offset + result.cumulative_offset

        self._log.success(
            f"measured true {self.nozzle} nozzle offset",
            initial=self.initial_nozzle_offset,
            measured=self.measured_nozzle_offset,
        )

        return self.measured_nozzle_offset

    def measure_mark(self, snapshot: VisionImage, *, save_timeline: bool = False) -> Vec2D:
        mark_diameter = 1.0

        result = detect_nozzle_marks(snapshot, diameter_mm=mark_diameter)

        if save_timeline:
            if isinstance(result, NozzleDetectionResult):
                result.create_annotation()
            snapshot.save_timeline("nozzle-mark.png")

        if isinstance(result, NozzleMarkDetectionFailure):
            msg = "couldn't find nozzle mark"
            raise PickAndPlaceError(msg)

        self._log.debug(f"found {len(result.marks)} marks")

        return result.marks[0].camera.xy

    def step_3_apply_results(self):
        if self.measured_nozzle_offset is None:
            msg = "must measure the true nozzle offset first"
            raise NotCalibratedError(msg)

        self.pnp.settings.nozzles[self.nozzle].offset = self.measured_nozzle_offset
        self._log.success(f"applied {self.nozzle} nozzle offset to pnp settings", offset=self.measured_nozzle_offset)

    def step_4_move_nozzle_to_homing_fiducial(self):
        self.pnp.move_nozzle_xy(self.nozzle, *self.pnp.settings.homing_fiducial_position, safe_z=True)
        self.pnp.move_nozzle_z(self.nozzle, self.pnp.settings.workplane_z + 1)
        self._log.info(f"moved {self.nozzle} over homing fiducial")


def _main():
    """Leash-based program to test out this calibration"""
    from glimmer.leash import Lumen

    lumen = Lumen()
    pnp = lumen.pnp
    cal = NozzleMarkOffsetCalibration(pnp, "left")

    with lumen:
        input("make sure machine is safe to home, then press enter to continue")

        pnp.calibrate_xy()

        cal.step_1_move_nozzle_above_mark_position()

        input("ink nozzle and press enter to continue")

        cal.step_2_make_and_measure_mark()

        input(
            "check snapshot-mark-annotated.webp and verify the camera is centered over mark and press enter to continue"
        )

        cal.step_3_apply_results()

        input("remove tape!")

        cal.step_4_move_nozzle_to_homing_fiducial()

        input("nozzle should be over homing fiducial now, press enter to move it back to safe z")

        pnp.move_safe_z()


if __name__ == "__main__":
    _main()
