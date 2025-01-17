# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Helpers for automated backlash measurement.

This is very rudimentary right now- it can measure basic backlash, but it doesn't provide any means of compensating
for it.

Refs:
- https://reprap.org/wiki/Backlash
- https://marlinfw.org/docs/gcode/M425.html
"""

from typing import Literal

import numpy as np

from glimmer.common import logging
from glimmer.common.format_units import mm
from glimmer.common.math import Vec2D
from glimmer.vision.fiducial_detection import detect_fiducials

from .errors import InvalidStateCalibrationError
from .pnp import PickAndPlace


class BacklashMeasurer:
    MM_PER_TURN = 40
    """How many mm it takes to make a full revolution of the stepper motor.

    The formula for this is:

        mm_per_turn = 360 / deg_per_step * microsteps / steps_per_mm

    For V3:

        mm_per_turn = (360 deg / 1.8 deg/step) * (256 / 1280 steps/mm) = 40 mm

    For V4:

        mm_per_turn = (360 deg / 1.8 deg/step) * (64 / 320 steps/mm) = 40 mm
    """

    def __init__(self, pnp: PickAndPlace, *, save_checkpoints: bool = False):
        super().__init__()
        self.pnp = pnp
        self.save_checkpoints = save_checkpoints
        self._log = logging.bind(prefix="backlash-measurement")

    def step_0_check_state(self):
        if not self.pnp.state().xy_calibrated:
            msg = "must be homed and x/y calibrated"
            raise InvalidStateCalibrationError(msg)

    def step_1_measure_x_backlash(self):
        self.step_0_check_state()

    def measure_axis_backlash(self, axis: Literal["x", "y"] = "x"):
        pnp = self.pnp
        home = pnp.config.homing_fiducial_location

        # We measure backlack by measuring the homing fiducial, moving the axis a certain distance and then moving it
        # back, and then measuring again. The difference between the fiducial measurements represents the backlash,
        # although its limited by the camera resolution.
        #
        # This is repeated several times using different distances. The distances are chosen specifically to exercise
        # at least a full rotation of the motor and idlers, as according to the RepRap wiki "backlash is distributed
        # over a full half turn rather than happening immediately on direction change".

        # Generates a sequence like [80, 47, 27, 16,  9,  5,  3,  2]
        distances = np.flip(np.geomspace(2, self.MM_PER_TURN * 2, num=8, dtype=int))
        # Combines the sequence with its negative, creates a sequence like [ 80, -80,  47, -47,  27, -27,  16, -16,   9,  -9,   5,  -5,   3, -3,   2,  -2]
        distances = np.transpose((distances, -distances)).flatten().astype(float)

        offsets: dict[float, float] = {}

        # Move to the homing fiducial and take an initial measurement.
        pnp.move_safe_z()
        pnp.move_xy(*home, safe_z=False)
        reference_measurement = self.measure_fid(dist=0)

        for dist in distances:
            move = Vec2D(dist, 0) if axis == "x" else Vec2D(0, dist)
            pnp.move_xy(*(home + move))
            pnp.move_xy(*home)

            measurement = self.measure_fid(dist=dist)

            offset = reference_measurement - measurement
            offsets[dist] = offset.x if axis == "x" else offset.y

            # Use the current measurement as the reference for the next iteration.
            reference_measurement = measurement

        # Summarize
        offsets_array = np.array(list(offsets.values()))
        mean = np.mean(offsets_array)
        std = np.std(offsets_array, ddof=1)
        pkpk = np.ptp(offsets_array)

        self._log.info(f"measured backlash for {axis}", mean=mm(mean), std=mm(std), pkpk=mm(pkpk))

        return offsets

    def measure_fid(self, axis: str = "", dist: int = 0, settle_time: float = 0.8):
        snapshot = self.pnp.take_snapshot("top", settle_time=settle_time)
        camera_pose = self.pnp.config.top_camera.pose()

        fids = detect_fiducials(
            snapshot,
            camera_pose=camera_pose,
            diameter_mm=1,
            margin=0.25,
        )

        if self.save_checkpoints:
            snapshot.save_checkpoints(f"snapshot-backlash-{axis}-_{dist}.webp")

        if not fids:
            raise RuntimeError()

        return fids[0].camera.xy


def _main():
    from rich import print

    from glimmer.leash import Lumen

    lumen = Lumen()

    with lumen:
        pnp = lumen.pnp

        pnp.calibrate_xy()

        bm = BacklashMeasurer(pnp, save_checkpoints=True)

        result = bm.measure_axis_backlash("x")

    print(result)


if __name__ == "__main__":
    _main()
