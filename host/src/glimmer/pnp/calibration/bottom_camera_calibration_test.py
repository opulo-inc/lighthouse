# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from dataclasses import dataclass, field
from typing import override

import pytest

from glimmer.common.geometry import TupleXY, Vec2
from glimmer.pnp.types import CameraSettings
from glimmer.pnp.vision import nozzle_detection_validation
from glimmer.simulator.simulator import Simulator
from glimmer.vision import VisionImage

from .bottom_camera_calibration import BottomCameraCalibrator
from .simulated_robots import SimulatedNozzleRobot


@dataclass(kw_only=True, slots=True)
class RobotStub(BottomCameraCalibrator.IRobot):
    bottom_camera_position_: Vec2 = field(default_factory=Vec2.zero)
    moves_: list[TupleXY] = field(default_factory=list)
    captures_: list[VisionImage] = field(default_factory=list)
    saved_settings_: CameraSettings | None = None

    @override
    def camera_position(self) -> Vec2:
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


def test_against_known_dataset(save_debug_images):
    dataset = nozzle_detection_validation.load_dataset(["n045"])["n045"]
    central_gt = list(dataset.values())[6]
    central_gt_camera = central_gt.image.camera_pose

    robot = RobotStub()
    robot.bottom_camera_position_ = central_gt_camera.position

    cal = BottomCameraCalibrator(
        robot=robot,
        seek_iterations=1,
        pattern_size=4,  # NOTE: Reference dataset is taken with a 4 mm pattern size.
        save_vision_timelines=save_debug_images,
    )

    # Step 1 - seek bottom camera by moving the nozzle to its center.
    # The reference image is chosen to be (essentially) dead center, so it should capture one image and return more or
    # less the starting position.

    robot.captures_ = [central_gt.image.copy()]

    cal.step_1_seek_nozzle_to_camera_center()

    assert cal.measured_camera_position is not None
    assert cal.measured_camera_position.is_close(central_gt_camera.position, 1e-3)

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


@dataclass(kw_only=True, slots=True)
class SimulatedRobot(SimulatedNozzleRobot, BottomCameraCalibrator.IRobot):
    saved_settings_: CameraSettings | None = None
    camera_position_: Vec2 | None = None

    @override
    def camera_position(self) -> Vec2:
        return Vec2(self.camera_position_ or self.actual_camera_position())

    def actual_camera_position(self) -> Vec2:
        return self.simulator_.lumen.bottom_camera_xyz().xy

    def actual_camera_pixels_per_mm(self) -> float:
        return self.simulator_.lumen.bottom_camera.pixels_per_mm

    @override
    def save_camera_settings(self, settings: CameraSettings) -> None:
        self.saved_settings_ = settings


@pytest.mark.slow
def test_against_simulation(save_debug_images):
    robot = SimulatedRobot.create_left()

    cal = BottomCameraCalibrator(
        robot=robot,
        seek_iterations=2,
        save_vision_timelines=save_debug_images,
    )

    # Step 1 - seek bottom camera by moving the nozzle to its center.
    # The simulator's default bottom_camera_position is already 100% accurate, so it should capture one image
    # and return more or less the starting position.

    cal.step_1_seek_nozzle_to_camera_center()

    assert cal.measured_camera_position is not None
    assert cal.measured_camera_position.is_close(robot.actual_camera_position(), 1e-3)

    # Step 2 - take and measure calibration images at different nozzle positions and calculate a camera matrix.
    # Since the simulator isn't introducing any additional weirdness, this should end up being quite close to the
    # simulator's configuration.

    cal.step_2_measure_camera_transform()

    calculated = cal.calculated_pose
    assert calculated is not None
    assert calculated.position.is_close(robot.actual_camera_position(), 1e-3)
    assert calculated.pixels_per_mm == pytest.approx(robot.actual_camera_pixels_per_mm(), rel=1e-3)

    # # Step 3 - apply the results to the pnp config.
    cal.step_3_apply_results()
    assert robot.saved_settings_ is not None
    assert robot.saved_settings_.matrix == calculated.camera.forward


@pytest.mark.slow
def test_against_simulation_off_center(save_debug_images):
    # Like the previous test, but doesn't start with a 100% correct estimate of the bottom camera's position.
    simulator = Simulator()
    robot = SimulatedRobot.create_left(
        simulator,
        camera_position_=simulator.lumen.bottom_camera_xyz().xy + Vec2(1, 2),
    )

    cal = BottomCameraCalibrator(
        robot=robot,
        # NOTE: At least 2 iterations is needed to find the camera center.
        seek_iterations=2,
        save_vision_timelines=save_debug_images,
    )

    cal.step_1_seek_nozzle_to_camera_center()

    assert cal.measured_camera_position is not None
    # Even though the starting position is incorrect, it should still end up close to the correct position after
    # iterative visual seeking.
    assert cal.measured_camera_position.is_close(robot.actual_camera_position(), 1e-3)

    cal.step_2_measure_camera_transform()
    calculated = cal.calculated_pose
    assert calculated is not None
    assert calculated.position.is_close(robot.actual_camera_position(), 1e-3)
    assert calculated.pixels_per_mm == pytest.approx(robot.actual_camera_pixels_per_mm(), rel=1e-3)


@pytest.mark.slow
def test_against_simulation_with_nozzle_positional_error(save_debug_images):
    # Tests the case of the nozzle having some positional error - for example, when manually calibrating the nozzle
    # offset some amount of positional error will be introduced. This error will stack and affect the camera position
    # results.
    simulator = Simulator()
    error = (0.5, -0.25)
    robot = SimulatedRobot.create_left(
        simulator,
        nozzle_offset_=Vec2(simulator.lumen.left_nozzle.offset) + error,
    )

    cal = BottomCameraCalibrator(
        robot=robot,
        seek_iterations=2,
        save_vision_timelines=save_debug_images,
    )

    cal.step_1_seek_nozzle_to_camera_center()

    assert cal.measured_camera_position is not None

    # Resulting position should be offset by the positional error.
    assert cal.measured_camera_position.is_close(robot.camera_position() + error, 1e-3)

    cal.step_2_measure_camera_transform()

    calculated = cal.calculated_pose
    assert calculated is not None
    assert cal.measured_camera_position.is_close(robot.camera_position() + error, 1e-3)
    # pixels per mm should be the same as without positional error, since it shouldn't affect relative distances.
    assert calculated.pixels_per_mm == pytest.approx(robot.actual_camera_pixels_per_mm(), rel=1e-3)


@pytest.mark.slow
def test_against_simulation_with_nozzle_runout(save_debug_images):
    # Tests the case of the nozzle having runout. This is a bit of an odd case since the way we're currently handling
    # camera calibration involves first doing a manual nozzle offset calibration followed immediately by the camera
    # position calibration, with _no rotation_ in between. This should mean that any runout doesn't matter, as the
    # nozzle was never rotated between calibrations. Regardless, it's useful to understand the behavior of the
    # calibration in this circumstance.

    robot = SimulatedRobot.create_left()
    robot.lumen_.left_nozzle.runout_circle = (0, 0, 1)
    robot.lumen_.left_nozzle.runout_phase = 45

    cal = BottomCameraCalibrator(
        robot=robot,
        seek_iterations=2,
        save_vision_timelines=save_debug_images,
    )

    cal.step_1_seek_nozzle_to_camera_center()

    assert cal.measured_camera_position is not None

    # Resulting position should be offset by the runout
    delta_position = robot.camera_position() - cal.measured_camera_position
    assert delta_position.magnitude() == pytest.approx(1, rel=1e-2)

    cal.step_2_measure_camera_transform()

    calculated = cal.calculated_pose
    assert calculated is not None
    # pixels per mm should be the same as without positional error, since it shouldn't affect relative distances.
    assert calculated.pixels_per_mm == pytest.approx(robot.actual_camera_pixels_per_mm(), rel=1e-3)
