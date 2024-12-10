# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


"""
Helpers for semi-automated nozzle offset calibration.

This method measures the true offset of the nozzle from the top camera by having the nozzle make a mark and then
measuring it with the top camera.

This requires:

1. A rough nozzle offset to start with, within 5mm or so of the true offset.
2. An ink stamp pad, like one used for fingerprinting.
3. Masking tape.
4. The N045 nozzle tip.

To perform this calibration:

1. Make sure the nozzle has the N045 tip.
2. Home the machine and visually calibrate its X/Y axes.
3. Call `step_1_move_nozzle_above_mark_location()`.
4. Apply at least two stacked pieces of masking tape on top of the mark location.
5. Manually apply a small amount of ink to the nozzle.
6. Call `step_2_make_and_measure_mark()`.
7. Visually confirm that the camera is centered on the mark.
8. Call `step_3_apply_results()`.
9. Remove the tape and optionally call `step_4_move_nozzle_to_homing_fiducial()`.

"""

from glimmer.common import logging
from glimmer.common.canvas2d.types import IImageBitmap
from glimmer.common.math import Vec2D, Vec3D
from glimmer.vision.circle_measurement import annotate_circles, find_circles_with_known_diameter
from glimmer.vision.opencv_image_bitmap import OpenCVImageBitmap
from glimmer.vision.ops import threshold_sauvola

from .errors import InvalidStateCalibrationError, MarkNotFoundError
from .pnp import PickAndPlace
from .visual_seek import VisualSeeker


class NozzleOffsetCalibration:
    def __init__(self, pnp: PickAndPlace, nozzle: str, mark_location: Vec3D | None = None):
        super().__init__()
        self.pnp = pnp
        self.nozzle = nozzle
        self.initial_nozzle_offset = pnp.config.nozzles[self.nozzle].offset
        self.measured_nozzle_offset = None

        if mark_location is None:
            mark_location = Vec3D(*self.pnp.config.homing_fiducial_location, self.pnp.config.workplane_z)

        self.mark_location = mark_location

        self._log = logging.bind(prefix="nozzle-offset-calibration")

    def step_0_check_state(self):
        if not self.pnp.state().xy_calibrated:
            msg = "must be homed and x/y calibrated"
            raise InvalidStateCalibrationError(msg)

        if self.initial_nozzle_offset == Vec2D(0, 0):
            msg = "nozzle must have a rough, initial offset"
            raise InvalidStateCalibrationError(msg)

    def step_1_move_nozzle_above_mark_location(self):
        self.step_0_check_state()

        self.pnp.move_nozzle(self.nozzle, *self.mark_location.xy, safe_z=True)
        self._log.success(f"moved {self.nozzle} nozzle over mark location, apply ink and call next step to continue")

    def step_2_make_and_measure_mark(self):
        self.step_2a_make_mark()
        self.step_2b_measure_mark()

    def step_2a_make_mark(self):
        self._log.debug("making mark using {self.nozzle} nozzle...", location=self.mark_location)
        self.pnp.move_nozzle(self.nozzle, *self.mark_location.xy, safe_z=True)
        self.pnp.move_nozzle_z(self.nozzle, z=self.mark_location.z)
        self.pnp.move_safe_z()
        self._log.success(f"made mark using {self.nozzle} nozzle")

    def step_2b_measure_mark(self):
        pnp = self.pnp

        def move_fn(x, y):
            return self.pnp.move(x, y, safe_z=True)

        def measure_fn():
            snapshot = pnp.take_snapshot("top", save_as="snapshot-mark.webp")
            return self.measure_mark(snapshot)

        seeker = VisualSeeker(move=move_fn, measure=measure_fn)
        result = seeker.seek(starting_location=self.mark_location.xy, iterations=3)
        self.measured_nozzle_offset = self.initial_nozzle_offset + result.offset_from_start

        self._log.success(
            f"measured true {self.nozzle} nozzle offset",
            initial=self.initial_nozzle_offset,
            measured=self.measured_nozzle_offset,
        )

        return self.measured_nozzle_offset

    def measure_mark(self, snapshot: IImageBitmap):
        snapshot = OpenCVImageBitmap(snapshot)

        ppmm = self.pnp.config.top_camera_ppmm
        mark_diameter = 1.0

        # Apply local thresholding to the image first to accomodate lower-contrast images.
        # The image can be rather low contrast due to the exposure being set for finding clear white, silver, or gold
        # on black, wheras this is a black mark on white/yellow paper. The sauvola technique is really good for text
        # and therefore good for our little ink mark.
        snapshot = threshold_sauvola(
            snapshot,
            # Using a window size of rougly twice the size of the mark results in pretty good local
            # contrast for the mark.
            window_size=int(mark_diameter * ppmm * 2),
            k=0.2,
        )

        marks = find_circles_with_known_diameter(
            snapshot,
            diameter_mm=1,
            ppmm=self.pnp.config.top_camera_ppmm,
            margin=0.2,
            circularity=0.6,
            blur=21,
        )

        self._log.debug(f"found {len(marks)} marks")

        if not marks:
            raise MarkNotFoundError()

        annotate_circles(snapshot, marks, draw_camera=True).save("snapshot-mark-annotated.webp")

        return Vec2D(marks[0].x, marks[0].y)

    def step_3_apply_results(self):
        if self.measured_nozzle_offset is None:
            msg = "must measure the true nozzle offset first"
            raise InvalidStateCalibrationError(msg)

        self.pnp.config.nozzles[self.nozzle].offset = self.measured_nozzle_offset
        self._log.success(f"applied {self.nozzle} nozzle offset to pnp.config", offset=self.measured_nozzle_offset)

    def step_4_move_nozzle_to_homing_fiducial(self):
        self.pnp.move_nozzle(self.nozzle, *self.pnp.config.homing_fiducial_location, safe_z=True)
        self.pnp.move_nozzle_z(self.nozzle, self.pnp.config.workplane_z + 1)
        self._log.info(f"moved {self.nozzle} over homing fiducial")


def _main():
    """Leash-based program to test out this calibration"""
    from glimmer.leash import Lumen

    lumen = Lumen()
    pnp = lumen.pnp
    cal = NozzleOffsetCalibration(pnp, "left")

    with lumen:
        pnp.calibrate_xy()

        cal.step_1_move_nozzle_above_mark_location()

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
