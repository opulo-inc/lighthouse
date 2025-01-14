# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Helpers for automated bottom camera calibration
"""

from glimmer.common import logging
from glimmer.common.canvas2d.types import IImageBitmap
from glimmer.common.math import Vec2D
from glimmer.pnp.types import CameraConfig
from glimmer.vision import VisionImage, nozzle_detection
from glimmer.vision.camera_transform import CameraTransform

from .errors import CalibrationError, InvalidStateCalibrationError, MeasurementError
from .pnp import PickAndPlace
from .visual_seek import VisualSeeker


class BottomCameraCalibration:
    def __init__(
        self,
        pnp: PickAndPlace,
        *,
        nozzle: str = "left",
        seek_iterations: int = 3,
        pattern_size: float = 1,
        save_checkpoints: bool = False,
    ):
        super().__init__()
        self.pnp = pnp
        self.nozzle = nozzle
        self.seek_iterations = seek_iterations
        self.pattern_size = pattern_size
        self.save_checkpoints = save_checkpoints

        self.camera_config = self.pnp.config.bottom_camera

        self.measured_camera_location = None
        self.calculated_camera_location = None
        self.measured_absolute_camera_transform = None
        self.measured_centered_camera_transform = None

        self._world_locations: list[Vec2D] = []
        self._image_locations: list[Vec2D] = []

        self._log = logging.bind(prefix="bottom-camera-calibration")

    def step_0_check_state(self):
        if not self.pnp.state().xy_calibrated:
            msg = "must be homed and x/y calibrated"
            raise InvalidStateCalibrationError(msg)

        # TODO: Check for fine nozzle offset calibration?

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

        starting_location = self.camera_config.location
        self._log.info(f"finding bottom camera center using {self.nozzle}...", starting_location=starting_location)

        result = seeker.seek(
            starting_location=starting_location,
            iterations=self.seek_iterations,
        )
        self.measured_camera_location = result.final_location

        self._log.success(
            f"found bottom camera center location using {self.nozzle} nozzle",
            location=self.measured_camera_location,
        )

        return self.measured_camera_location

    def measure_nozzle(self, snapshot: IImageBitmap):
        snapshot = VisionImage(snapshot)
        camera_transform = self.camera_config.camera_transform()

        nozzle_location = nozzle_detection.detect_nozzle(
            snapshot,
            camera_transform=camera_transform,
            create_checkpoints=self.save_checkpoints,
        )

        if self.save_checkpoints:
            snapshot.save_checkpoints("bottom-camera-calibration.webp")

        if nozzle_location is None:
            msg = "Nozzle not found"
            raise MeasurementError(msg)

        self._log.debug(f"found nozzle at {nozzle_location.world}")

        return nozzle_location.world.xy

    def step_2_measure_camera_transform(self):
        self._log.info(f"measuring bottom camera transform using {self.nozzle} nozzle...")

        self.step_2a_take_calibration_images()
        self.step_2b_calculate_camera_matrix()
        self.step_2c_move_to_camera_center()

    def step_2a_take_calibration_images(self):
        if self.measured_camera_location is None:
            raise InvalidStateCalibrationError()

        passthrough_transform = CameraTransform.create_passthrough(image_size=self.camera_config.image_size)
        coords = [self.measured_camera_location + offset for offset in _generate_diamond_pattern(self.pattern_size)]

        self._image_locations = []
        self._world_locations = []

        self._log.info(f"taking {len(coords)} measurements...")

        for n, xy in enumerate(coords):
            self.pnp.move_nozzle_xy(self.nozzle, *xy, safe_z=True)

            save_as = (
                f"bottom-camera-calibration-n-{n}-x-{xy.x:0.3f}-y-{xy.y:0.3f}.webp" if self.save_checkpoints else None
            )

            snapshot = self.pnp.take_snapshot(
                "bottom",
                save_as=save_as,
            )

            result = nozzle_detection.detect_nozzle(
                snapshot,
                camera_transform=passthrough_transform,
            )

            if result is None:
                msg = "could not detect nozzle in calibration image {n} at {xy}"
                raise CalibrationError(msg)

            self._image_locations.append(result.image.xy)
            self._world_locations.append(xy)

        self._log.success("finished taking measurements")

    def step_2b_calculate_camera_matrix(self):
        calculated = CameraTransform.create_from_corresponding_points(
            world_points=self._world_locations,
            image_points=self._image_locations,
            image_size=self.camera_config.image_size,
        )

        self.calculated_camera_location = calculated.world_location
        self.measured_absolute_camera_transform = calculated
        self.measured_centered_camera_transform = calculated.create_centered()

        self._log.success(
            f"measured camera transform using {self.nozzle} nozzle",
            measured_location=self.measured_camera_location,
            calculated_location=self.calculated_camera_location,
            pxmm=self.measured_centered_camera_transform.pixels_per_mm,
            matrix=self.measured_centered_camera_transform.matrix,
        )

        return calculated

    def step_2c_move_to_camera_center(self):
        if self.measured_absolute_camera_transform is None:
            raise InvalidStateCalibrationError()

        self.pnp.move_nozzle_xy(self.nozzle, *self.measured_absolute_camera_transform.world_location)

        self._log.info(f"moved {self.nozzle} over bottom camera")

    def step_3_apply_results(self):
        location = self.measured_camera_location
        absolute = self.measured_absolute_camera_transform
        centered = self.measured_centered_camera_transform

        if absolute is None or centered is None or location is None:
            raise InvalidStateCalibrationError()

        self.pnp.config.bottom_camera = CameraConfig(
            matrix=centered.matrix,
            image_size=centered.image_size,
            location=location,
            pixels_per_mm=centered.pixels_per_mm,
            flip_y=centered.flip_y,
        )
        self._log.success("applied bottom camera measurements to pnp.config", config=self.pnp.config.bottom_camera)


def _generate_diamond_pattern(size: float = 1):
    return (
        Vec2D(x * size, y * size)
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
    from glimmer.leash import Lumen

    lumen = Lumen()
    pnp = lumen.pnp
    cal = BottomCameraCalibration(pnp)

    with lumen:
        input("make sure machine is safe to home, then press enter to continue")

        pnp.calibrate_xy()

        cal.step_1_seek_nozzle_to_camera_center()
        cal.step_2_measure_camera_transform()
        cal.step_3_apply_results()

        print("done!")


if __name__ == "__main__":
    _main()
