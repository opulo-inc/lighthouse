# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Helpers for automated bottom camera calibration.

This calibration uses the nozzle to do a series of measurements in camera space and so requires an accurate nozzle
offset to work well. The nozzle offset can be calibrated using `nozzle_mark_offset_calibration` (not
`nozzle_offset_calibration`, as that requires the camera position to work properly).
"""

from glimmer.common import logging
from glimmer.common.geometry import CameraPose, Vec2D
from glimmer.common.geometry.camera_pose import CameraPosedValue
from glimmer.common.geometry.circle import Circle
from glimmer.pnp.errors import NotCalibratedError, PickAndPlaceError
from glimmer.pnp.pnp import PickAndPlace
from glimmer.pnp.types import CameraSettings
from glimmer.pnp.vision import nozzle_detection
from glimmer.pnp.visual_seek import VisualSeeker, VisualSeekFailure
from glimmer.vision import VisionImage


class BottomCameraCalibration:
    def __init__(
        self,
        pnp: PickAndPlace,
        *,
        nozzle: str = "left",
        seek_iterations: int = 3,
        pattern_size: float = 1,
        save_timeline: bool = False,
    ):
        super().__init__()
        self.pnp = pnp
        self.nozzle = nozzle
        self.seek_iterations = seek_iterations
        self.pattern_size = pattern_size
        self.save_timeline = save_timeline

        self.camera_config = self.pnp.settings.bottom_camera

        self.measured_camera_position = None
        self.calculated_pose = None

        self._world_positions: list[Vec2D] = []
        self._image_positions: list[Vec2D] = []

        self._log = logging.bind(prefix="bottom-camera-calibration")

    def step_0_check_state(self):
        if not self.pnp.state().xy_calibrated:
            msg = "must be homed and x/y calibrated"
            raise NotCalibratedError(msg)

        # TODO: Check for fine nozzle offset calibration?

    def step_1_seek_nozzle_to_camera_center(self):
        self.step_0_check_state()

        pnp = self.pnp

        # TODO: Consolidate this with nozzle_offset_calibration into something like `create_nozzle_seeker`
        def move_fn(x, y):
            self.pnp.move_nozzle_xy(self.nozzle, x, y, safe_z=True)

        def snapshot_fn() -> VisionImage:
            return pnp.take_snapshot("bottom")

        def measure_fn(image: VisionImage):
            tip = self.measure_nozzle(image, save_as="bottom-camera-calibration-0.png")
            offset = tip.camera.xy
            # NOTE: Offset must be negated here since the nozzle is moving within the camera's frame instead
            # of the other way around.
            return -offset

        seeker = VisualSeeker(move_fn=move_fn, snapshot_fn=snapshot_fn, measure_fn=measure_fn)

        starting_position = self.camera_config.position
        self._log.info(f"finding bottom camera center using {self.nozzle}...", starting_position=starting_position)

        result = seeker.seek(
            starting_position=starting_position,
            iterations=self.seek_iterations,
        )

        if isinstance(result, VisualSeekFailure):
            msg = "could not find nozzle in camera viewport"
            raise PickAndPlaceError(msg)

        self.measured_camera_position = result.next_measurement_position

        self._log.success(
            f"found bottom camera center position using {self.nozzle} nozzle",
            position=self.measured_camera_position,
        )

        return self.measured_camera_position

    def measure_nozzle(self, image: VisionImage, save_as: str | None = None) -> CameraPosedValue[Circle]:
        result = nozzle_detection.detect_nozzle(
            image,
        )

        if self.save_timeline and save_as:
            if isinstance(result, nozzle_detection.NozzleDetectionResult):
                result.create_annotation()
            image.save_timeline(save_as)

        if isinstance(result, nozzle_detection.NozzleDetectionFailure):
            msg = "Nozzle not found"
            raise PickAndPlaceError(msg)

        self._log.debug(f"found nozzle at {result.tip.camera:0.3z:sh}")

        return result.tip

    def step_2_measure_camera_transform(self):
        self._log.info(f"measuring bottom camera transform using {self.nozzle} nozzle...")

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

        for n, xy in enumerate(coords):
            self.pnp.move_nozzle_xy(self.nozzle, *xy, safe_z=True)

            save_as = f"bottom-camera-calibration-n-{n}-x-{xy.x:0.3f}-y-{xy.y:0.3f}.png" if self.save_timeline else None

            image = self.pnp.take_snapshot("bottom")
            result = self.measure_nozzle(image, save_as=save_as)

            # HACK: Somewhat- perhaps there's a cleaner way to do this.
            # Unlike most cases of nozzle detection, we actually need the pixel result here. Since the image can be
            # cropped during detection, the image.xy will point to the cropped center instead of the original center.
            # This accounts for that.
            adjusted_xy_px = Vec2D(self.camera_config.image_size[0] / 2, self.camera_config.image_size[1] / 2) + (
                result.camera_pose.image_center - result.image.xy
            )

            self._image_positions.append(adjusted_xy_px)
            self._world_positions.append(xy)

        self._log.success("finished taking measurements")

    def step_2b_calculate_camera_matrix(self):
        calculated = CameraPose.create_from_corresponding_points(
            world_points=self._world_positions,
            image_points=self._image_positions,
            image_size=self.camera_config.image_size,
        )

        self.calculated_pose = calculated

        self._log.success(
            f"measured camera transform using {self.nozzle} nozzle",
            measured_position=self.measured_camera_position,
            calculated_position=self.calculated_pose.position,
            pxmm=self.calculated_pose.pixels_per_mm,
            pose=self.calculated_pose,
        )

        return calculated

    def step_2c_move_to_camera_center(self):
        if self.calculated_pose is None:
            msg = "camera pose not calculated yet"
            raise NotCalibratedError(msg)

        self.pnp.move_nozzle_xy(self.nozzle, *self.calculated_pose.position)

        self._log.info(f"moved {self.nozzle} over bottom camera")

    def step_3_apply_results(self):
        if self.calculated_pose is None or self.measured_camera_position is None:
            msg = "camera pose not calculated yet"
            raise NotCalibratedError(msg)

        self.pnp.settings.bottom_camera = CameraSettings(
            matrix=self.calculated_pose.camera.forward,
            image_size=self.calculated_pose.image_size,
            position=self.measured_camera_position,
            pixels_per_mm=self.calculated_pose.pixels_per_mm,
            flip_y=True,
        )
        self._log.success("applied bottom camera measurements to pnp settings", config=self.pnp.settings.bottom_camera)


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
