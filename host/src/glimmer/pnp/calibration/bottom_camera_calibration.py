# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Helpers for automated bottom camera calibration.

This calibration uses the nozzle to do a series of measurements in camera space and so requires an accurate nozzle
offset to work well. The nozzle offset can be calibrated using `nozzle_mark_offset_calibration` (not
`nozzle_offset_calibration`, as that requires the camera position to work properly).
"""

from typing import Protocol

from glimmer.common import logging
from glimmer.common.geometry import CameraPose, Vec2D
from glimmer.pnp.errors import NotCalibratedError, PickAndPlaceError
from glimmer.pnp.nozzle_seeker import create_nozzle_seeker
from glimmer.pnp.types import CameraSettings
from glimmer.pnp.vision import nozzle_detection
from glimmer.pnp.vision.result import raise_if_failure
from glimmer.vision import VisionImage


class IRobot(Protocol):
    def camera_position(self) -> Vec2D:
        """Returns the **bottom** camera's position"""
        ...

    def move(self, x: float, y: float) -> None:
        """Moves the **nozzle**. Assumes that Z will be set to the focal Z plane for the bottom camera."""
        ...

    def capture_image(self) -> VisionImage:
        """Captures an image from the **bottom** camera."""
        ...

    def save_camera_settings(self, settings: CameraSettings) -> None:
        """Saves settings for the **bottom** camera."""
        ...


class BottomCameraCalibrator:
    IRobot = IRobot

    def __init__(
        self,
        robot: IRobot,
        *,
        nozzle_detector: nozzle_detection.NozzleDetectionFn | None = None,
        seek_iterations: int = 3,
        pattern_size: float = 1,
        save_vision_timelines: bool = True,
    ):
        super().__init__()
        self.robot = robot
        self.nozzle_detector = nozzle_detector if nozzle_detector is not None else nozzle_detection.NozzleDetector()
        self.seek_iterations = seek_iterations
        self.pattern_size = pattern_size
        self.save_vision_timelines = save_vision_timelines

        self.measured_camera_position = None
        self.calculated_pose = None

        self._image_size = (0, 0)
        self._world_positions: list[Vec2D] = []
        self._image_positions: list[Vec2D] = []

        self._log = logging.bind(prefix="bottom-camera-calibration")

    def step_1_seek_nozzle_to_camera_center(self):
        seeker = create_nozzle_seeker(
            move_fn=self.robot.move,
            capture_image_fn=self.robot.capture_image,
            detection_fn=self.nozzle_detector,
            save_timelines="bottom-camera-calibration.png" if self.save_vision_timelines else False,
        )

        starting_position = self.robot.camera_position()

        self._log.info(f"finding bottom camera center using nozzle starting at {starting_position:0.3z:s}")

        result = seeker.seek(
            starting_position=starting_position,
            iterations=self.seek_iterations,
        )

        result = raise_if_failure(
            result,
            PickAndPlaceError("could not find nozzle in camera viewport"),
        )

        self.measured_camera_position = result.next_measurement_position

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

        for n, xy in enumerate(coords):
            self.robot.move(*xy)

            save_as = f"bottom-camera-calibration-{n}.png" if self.save_vision_timelines else False

            image = self.robot.capture_image()
            self._image_size = image.width, image.height
            result = self.nozzle_detector(image)

            if save_as:
                image.timeline.save_chart(save_as)

            result = raise_if_failure(result, PickAndPlaceError("could not find nozzle"))

            # HACK: Somewhat- perhaps there's a cleaner way to do this.
            # Unlike most cases of nozzle detection, we actually need the pixel result here. Since the image can be
            # cropped during detection, the image.xy will point to the cropped center instead of the original center.
            # This accounts for that.
            adjusted_xy_px = Vec2D(self._image_size[0] / 2, self._image_size[1] / 2) + (
                result.image.camera_pose.image_center - result.tip.image.xy
            )

            self._image_positions.append(adjusted_xy_px)
            self._world_positions.append(xy)

        self._log.success("finished taking measurements")

    def step_2b_calculate_camera_matrix(self) -> CameraPose:
        calculated = CameraPose.create_from_corresponding_points(
            world_points=self._world_positions,
            image_points=self._image_positions,
            image_size=self._image_size,
        )

        self.calculated_pose = calculated

        self._log.success(
            "measured bottom camera transform",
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

        self.robot.move(*self.calculated_pose.position)

        self._log.info("moved nozzle  over bottom camera")

    def step_3_apply_results(self):
        if self.calculated_pose is None or self.measured_camera_position is None:
            msg = "camera pose not calculated yet"
            raise NotCalibratedError(msg)

        settings = CameraSettings(
            matrix=self.calculated_pose.camera.forward,
            image_size=self.calculated_pose.image_size,
            position=self.measured_camera_position,
            pixels_per_mm=self.calculated_pose.pixels_per_mm,
            flip_y=True,
        )

        self.robot.save_camera_settings(settings)
        self._log.success("applied bottom camera measurements", settings=settings)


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
    from glimmer.pnp.pnp_calibration_robots import BottomCameraCalibrationRobot

    lumen = Lumen()
    pnp = lumen.pnp
    robot = BottomCameraCalibrationRobot(pnp, "left")
    cal = BottomCameraCalibrator(
        robot,
        save_vision_timelines=True,
    )

    with lumen:
        input("make sure machine is safe to home, then press enter to continue")

        pnp.calibrate_xy()
        cal.step_1_seek_nozzle_to_camera_center()
        cal.step_2_measure_camera_transform()
        cal.step_3_apply_results()

        print("done!")


if __name__ == "__main__":
    _main()
