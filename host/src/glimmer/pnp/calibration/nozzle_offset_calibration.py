# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Helpers for automated nozzle offset calibration.

This calibration uses the bottom camera to do a fully automated calibration of the nozzle's offset. This **requires**
an accurate bottom camera location which can be obtained using `bottom_camera_calibration`.
"""

from glimmer.common import logging
from glimmer.common.canvas2d import IImageBitmap
from glimmer.pnp.errors import InvalidStateCalibrationError, MeasurementError
from glimmer.pnp.pnp import PickAndPlace
from glimmer.pnp.vision import nozzle_detection
from glimmer.pnp.visual_seek import VisualSeeker
from glimmer.vision import VisionImage


class NozzleOffsetCalibration:
    def __init__(
        self,
        pnp: PickAndPlace,
        *,
        nozzle: str = "left",
        seek_iterations: int = 3,
        save_annotations: bool = False,
    ):
        super().__init__()
        self.pnp = pnp
        self.nozzle = nozzle
        self.seek_iterations = seek_iterations
        self.save_annotations = save_annotations

        self.camera_config = self.pnp.settings.bottom_camera

        self.measured_nozzle_position = None
        self.measured_nozzle_offset = None

        self._log = logging.bind(prefix="nozzle-offset-calibration")

    def step_0_check_state(self):
        if not self.pnp.state().xy_calibrated:
            msg = "must be homed and x/y calibrated"
            raise InvalidStateCalibrationError(msg)

        # TODO: Check for bottom camera calibration?

    def step_1_seek_nozzle_to_camera_center(self):
        self.step_0_check_state()

        pnp = self.pnp

        def move_fn(x, y):
            return self.pnp.move_nozzle_xy(self.nozzle, x, y, safe_z=True)

        def measure_fn():
            snapshot = pnp.take_snapshot("bottom")
            offset = self.measure_nozzle(snapshot)
            # NOTE: Offset must be negated here since the nozzle is moving within the camera's frame instead
            # of the other way around.
            return -offset

        seeker = VisualSeeker(move=move_fn, measure=measure_fn)

        starting_position = self.camera_config.position
        self._log.info(f"finding {self.nozzle} nozzle position ...", starting_position=starting_position)

        pnp.rotate_nozzle(self.nozzle, 0)
        result = seeker.seek(
            starting_position=starting_position,
            iterations=self.seek_iterations,
        )

        self.measured_nozzle_position = result.final_position
        self.measured_nozzle_offset = result.final_position - pnp.state().head_position

        self._log.success(
            f"{self.nozzle} nozzle located",
            position=self.measured_nozzle_position,
            offset=self.measured_nozzle_offset,
        )

        return self.measured_nozzle_position

    def measure_nozzle(self, snapshot: IImageBitmap):
        snapshot = VisionImage(snapshot)

        nozzle_position = nozzle_detection.detect_nozzle(
            snapshot,
            create_annotations=self.save_annotations,
        )

        if self.save_annotations:
            snapshot.save_all("nozzle-offset-calibration.webp")

        if nozzle_position is None:
            msg = "Nozzle not found"
            raise MeasurementError(msg)

        self._log.debug(f"found nozzle at {nozzle_position.camera}")

        return nozzle_position.camera.xy

    def step_2_apply_results(self):
        if self.measured_nozzle_position is None or self.measured_nozzle_offset is None:
            raise InvalidStateCalibrationError()

        settings = self.pnp.settings.nozzles[self.nozzle]

        settings.offset = self.measured_nozzle_offset

        self._log.success(f"applied {self.nozzle} offset to pnp settings", nozzle_settings=settings)


def _main():
    """Leash-based program to test out this calibration"""
    from glimmer.leash import Lumen

    lumen = Lumen()
    pnp = lumen.pnp
    cal = NozzleOffsetCalibration(pnp)

    with lumen:
        input("make sure machine is safe to home, then press enter to continue")

        pnp.calibrate_xy()

        cal.step_1_seek_nozzle_to_camera_center()
        cal.step_2_apply_results()

        print("done!")


if __name__ == "__main__":
    _main()
