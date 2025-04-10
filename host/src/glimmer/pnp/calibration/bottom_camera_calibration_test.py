# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from dataclasses import dataclass, field
from typing import override

import pytest

from glimmer.common.geometry import TupleXY, Vec2D
from glimmer.pnp.calibration.bottom_camera_calibration import BottomCameraCalibrator
from glimmer.pnp.errors import PickAndPlaceError
from glimmer.pnp.types import CameraSettings
from glimmer.pnp.vision import nozzle_detection_validation
from glimmer.vision import VisionImage


@dataclass(kw_only=True, slots=True)
class RobotStub(BottomCameraCalibrator.IRobot):
    is_homed_: bool = False
    is_xy_calibrated_: bool = False
    bottom_camera_position_: Vec2D = field(default_factory=Vec2D.zero)
    moves_: list[TupleXY] = field(default_factory=list)
    captures_: list[VisionImage] = field(default_factory=list)
    saved_settings_: CameraSettings | None = None

    @override
    def is_homed(self) -> bool:
        return self.is_homed_

    @override
    def is_xy_calibrated(self) -> bool:
        return self.is_xy_calibrated_

    @override
    def bottom_camera_position(self) -> Vec2D:
        return self.bottom_camera_position_

    @override
    def move(self, x: float, y: float) -> None:
        self.moves_.append((x, y))

    @override
    def capture_image(self) -> VisionImage:
        return self.captures_.pop(0)

    @override
    def save_camera_settings(self, settings: CameraSettings) -> None:
        self.saved_settings_ = settings


def test_bottom_camera_calibration():
    dataset = nozzle_detection_validation.load_dataset(["n045"])["n045"]
    central_gt = list(dataset.values())[6]
    central_gt_camera = central_gt.image.camera_pose

    robot = RobotStub()
    robot.bottom_camera_position_ = central_gt_camera.position

    cal = BottomCameraCalibrator(
        robot=robot,
        seek_iterations=1,
        pattern_size=4,  # NOTE: Reference dataset is taken with a 4 mm pattern size.
        save_vision_timelines=False,
    )

    # Step 0 - make sure PNP is homed
    with pytest.raises(PickAndPlaceError):
        cal.step_0_check_state()

    robot.is_homed_ = True
    robot.is_xy_calibrated_ = True

    cal.step_0_check_state()

    # Step 1 - seek bottom camera by moving the nozzle to its center.
    # The reference image is chosen to be (essentially) dead center, so it should capture one image and return more or
    # less the starting position.

    robot.captures_ = [central_gt.image.copy()]

    cal.step_1_seek_nozzle_to_camera_center()

    assert cal.measured_camera_position is not None
    assert cal.measured_camera_position.is_close(central_gt_camera.position, 1e-4)

    # Step 2 - take and measure calibration images at different nozzle positions and calculate a camera matrix.
    # Reference images are in the same diamond pattern expected by take_calibration_images.
    # Should return a matrix close enough to our known dataset's matrix.

    robot.captures_ = [gt.image for gt in dataset.values()]

    cal.step_2_measure_camera_transform()

    assert len(cal._world_positions) == len(cal._image_positions) == len(dataset)  # pyright: ignore[reportPrivateUsage]

    calculated = cal.calculated_pose
    assert calculated is not None
    assert calculated.pixels_per_mm == pytest.approx(central_gt_camera.pixels_per_mm, rel=1e-2)
    assert calculated.position.is_close(central_gt_camera.position, rel=1e-3)

    # Step 3 - apply the results to the pnp config.
    cal.step_3_apply_results()

    assert robot.saved_settings_ is not None
    assert robot.saved_settings_.matrix == calculated.camera.forward
