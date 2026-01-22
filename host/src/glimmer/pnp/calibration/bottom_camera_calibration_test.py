# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import random
from dataclasses import dataclass, field
from typing import override

import pytest

from glimmer import simulator
from glimmer.common.geometry import TupleXY, Vec2
from glimmer.common.geometry.vec2 import Vec2Like
from glimmer.pnp.vision import nozzle_detection_validation
from glimmer.simulator.simulator import Simulator
from glimmer.vision import VisionImage

from .bottom_camera_calibration import BottomCameraCalibrator, CameraCalibrationResult

CENTRAL_POSITIONAL_TOLERANCE = (0.0001, 0.0001)  # mm
REPROJECTION_CENTRAL_POSITIONAL_TOLERANCE = (0.002, 0.002)  # mm
PIXEL_PER_MM_TOLERANCE = (0.01, 0.01)


@dataclass(kw_only=True, slots=True)
class RobotStub(BottomCameraCalibrator.IRobot):
    bottom_camera_position_: Vec2 = Vec2()
    moves_: list[TupleXY] = field(default_factory=list)
    captures_: list[VisionImage] = field(default_factory=list)
    saved_calibration_: CameraCalibrationResult | None = None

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
    def save_camera_calibration(self, calibration) -> None:
        self.saved_calibration_ = calibration


@pytest.mark.slow
@pytest.mark.parametrize(
    ("dataset_name", "pattern_size"),
    [
        ("n045", 4),
        ("n045-2", 1),
    ],
)
def test_against_known_dataset(dataset_name: str, pattern_size: int, save_debug_image_name):
    dataset = nozzle_detection_validation.load_dataset(dataset_name)
    central_gt = list(dataset.values())[6]
    true_pose = central_gt.image.camera_pose

    robot = RobotStub()
    robot.bottom_camera_position_ = true_pose.position

    cal = BottomCameraCalibrator(
        robot=robot,
        seek_iterations=1,
        pattern_size=pattern_size,
    )

    # Step 1 - seek bottom camera by moving the nozzle to its center.
    # The reference image is chosen to be (essentially) dead center, so it should capture one image and return exactly
    # the starting position

    robot.captures_ = [central_gt.image.copy()]

    cal.step_1_seek_nozzle_to_camera_center()

    assert cal.camera_position == true_pose.position, "should not have needed to move from the reference position"

    # Step 2 - take and measure calibration images at different nozzle positions and calculate a camera matrix.
    # Reference images are in the same diamond pattern expected by take_calibration_images.
    # Should return a matrix close enough to our known dataset's matrix.

    robot.captures_ = [*(gt.image for gt in dataset.values()), central_gt.image.copy()]

    result = cal.step_2_measure_camera_transform()

    if save_debug_image_name:
        result.annotated_image.save(save_debug_image_name)

    # This pose is based on the position obtained by visual seek and the pixels/mm obtained via affine transformation,
    # so it should be extremely close to the true pose.
    pose = result.pose

    assert result.pose.position == true_pose.position, "should be exactly the reference center position"
    assert pose.pixels_per_mm == pytest.approx(true_pose.pixels_per_mm, *PIXEL_PER_MM_TOLERANCE), (
        "should be close to the reference pixels/mm"
    )

    # This pose is based on estimated affine transformation, so it will differ very slightly from the true pose.
    estimated_pose = result.calculated_pose
    assert estimated_pose.position.is_close(true_pose.position, *REPROJECTION_CENTRAL_POSITIONAL_TOLERANCE), (
        "should be close the reference center position"
    )

    # Step 3 - apply the results to the pnp config.
    result = cal.step_3_apply_results()

    assert robot.saved_calibration_ is not None, "should have saved the calibration"


@dataclass(kw_only=True, slots=True)
class SimulatedNozzleRobot(simulator.SimulatedNozzleRobot):
    """Extends the basic simulated nozzle robot with features for testing calibrating nozzle offset."""

    # This allows the working nozzle offset to different from the "real" offset in the model.
    nozzle_offset_: Vec2Like | None = None
    wobble_: float | None = None

    def nozzle_offset(self) -> Vec2:
        return Vec2(self.nozzle_offset_ or self.nozzle_.offset)

    @override
    def move(self, x: float, y: float) -> None:
        self.lumen_.move_safe_z()

        dst = Vec2(x, y) - self.nozzle_offset()

        if self.wobble_:
            wobble = Vec2(random.uniform(0.0001, self.wobble_), 0).rotate(random.uniform(0, 360))
            dst += wobble

        self.lumen_.move_xy(dst)

    @override
    def move_relative(self, x: float, y: float) -> None:
        xy = self.lumen_.xy() + self.nozzle_offset()
        self.move(*(xy + Vec2(x, y)))

    def save_nozzle_offset(self, offset: Vec2) -> None:
        self.nozzle_offset_ = offset


@dataclass(kw_only=True, slots=True)
class SimulatedRobot(SimulatedNozzleRobot, BottomCameraCalibrator.IRobot):
    saved_calibration_: CameraCalibrationResult | None = None
    camera_position_: Vec2 | None = None

    @override
    def camera_position(self) -> Vec2:
        return Vec2(self.camera_position_ or self.actual_camera_position())

    def actual_camera_position(self) -> Vec2:
        return self.simulator_.lumen.bottom_camera_xyz().xy

    def actual_camera_pixels_per_mm(self) -> float:
        return self.simulator_.lumen.bottom_camera.pixels_per_mm

    @override
    def save_camera_calibration(self, calibration) -> None:
        self.saved_calibration_ = calibration


@pytest.mark.slow
def test_against_simulation(save_debug_image_name):
    robot = SimulatedRobot.create_left()

    cal = BottomCameraCalibrator(robot=robot)

    # Step 1 - seek bottom camera by moving the nozzle to its center.
    # The simulator's default bottom_camera_position is already 100% accurate, so it should be almost exactly the true
    # position.

    result = cal.step_1_seek_nozzle_to_camera_center()

    if save_debug_image_name:
        # result.original_images[0].save("original.png")
        result.save_charts(save_debug_image_name)

    assert cal.camera_position is not None
    assert cal.camera_position.is_close(robot.actual_camera_position(), *CENTRAL_POSITIONAL_TOLERANCE)

    # Step 2 - take and measure calibration images at different nozzle positions and calculate a camera matrix.
    # Since the simulator isn't introducing any additional weirdness, this should end up being quite close to the
    # simulator's configuration.

    result = cal.step_2_measure_camera_transform()

    if save_debug_image_name:
        result.annotated_image.save(save_debug_image_name)

    assert result.pose.position.is_close(robot.actual_camera_position(), *CENTRAL_POSITIONAL_TOLERANCE)
    assert result.pose.pixels_per_mm == pytest.approx(robot.actual_camera_pixels_per_mm(), *PIXEL_PER_MM_TOLERANCE)

    # # Step 3 - apply the results to the pnp config.
    cal.step_3_apply_results()
    assert robot.saved_calibration_ is not None


@pytest.mark.slow
def test_against_simulation_with_bad_initial_estimate(save_debug_image_name):
    # Like the previous test, but doesn't start with a 100% correct estimate of the bottom camera's position.
    simulator = Simulator()
    robot = SimulatedRobot.create_left(
        simulator,
        camera_position_=simulator.lumen.bottom_camera_xyz().xy + Vec2(1, 2),
    )

    cal = BottomCameraCalibrator(
        robot=robot,
        # NOTE: At least 2 iterations is needed to find the camera center since it's not perfect.
        seek_iterations=2,
    )

    cal.step_1_seek_nozzle_to_camera_center()

    assert cal.camera_position is not None

    # Even though the starting position is incorrect, it should still end up very, very close to the correct position
    # after iterative visual seeking.
    assert cal.camera_position.is_close(robot.actual_camera_position(), *CENTRAL_POSITIONAL_TOLERANCE)

    result = cal.step_2_measure_camera_transform()

    if save_debug_image_name:
        result.annotated_image.save(save_debug_image_name)

    assert result.pose.position.is_close(robot.actual_camera_position(), *CENTRAL_POSITIONAL_TOLERANCE)
    assert result.pose.pixels_per_mm == pytest.approx(robot.actual_camera_pixels_per_mm(), *PIXEL_PER_MM_TOLERANCE)


@pytest.mark.slow
def test_against_simulation_with_nozzle_offset(save_debug_image_name):
    # Tests the case of the nozzle having some positional error - for example, when manually calibrating the nozzle
    # offset some amount of constant positional error will be introduced. This error will stack and affect the camera
    # position results.
    simulator = Simulator()
    error = (0.4, -0.2)

    robot = SimulatedRobot.create_left(
        simulator,
        nozzle_offset_=Vec2(simulator.lumen.left_nozzle.offset) + error,
    )

    true_position = robot.camera_position()
    true_position_plus_error = true_position + error

    cal = BottomCameraCalibrator(robot=robot)

    cal.step_1_seek_nozzle_to_camera_center()

    # Measured position should be offset by the positional error.
    assert cal.camera_position is not None
    assert cal.camera_position != true_position
    assert cal.camera_position.is_close(true_position_plus_error, *CENTRAL_POSITIONAL_TOLERANCE)

    result = cal.step_2_measure_camera_transform()

    if save_debug_image_name:
        result.annotated_image.save(save_debug_image_name)

    assert result.pose.position.is_close(true_position_plus_error, *CENTRAL_POSITIONAL_TOLERANCE)
    # pixels per mm should be the same as without positional error, since it shouldn't affect relative distances.
    assert result.pose.pixels_per_mm == pytest.approx(robot.actual_camera_pixels_per_mm(), *PIXEL_PER_MM_TOLERANCE)


@pytest.mark.slow
def test_against_simulation_with_wobble(save_debug_image_name):
    # Tests the case of the nozzle having some amount of non-constant "wobble" - positional error that is different
    # in each captured image.
    simulator = Simulator()

    robot = SimulatedRobot.create_left(simulator)
    true_position = robot.camera_position()

    cal = BottomCameraCalibrator(robot=robot)

    cal.step_1_seek_nozzle_to_camera_center()

    assert cal.camera_position is not None
    assert cal.camera_position.is_close(true_position, *CENTRAL_POSITIONAL_TOLERANCE)

    # Introduce wobble during pose estimation. Camera position should remain true, but the other parameters may vary.
    robot.wobble_ = 0.05

    result = cal.step_2_measure_camera_transform()

    assert result.pose.position.is_close(true_position, *CENTRAL_POSITIONAL_TOLERANCE)
    assert result.pose.pixels_per_mm == pytest.approx(robot.actual_camera_pixels_per_mm(), rel=1e-1)

    if save_debug_image_name:
        result.annotated_image.save(save_debug_image_name)


@pytest.mark.slow
def test_against_simulation_with_nozzle_runout(save_debug_image_name):
    # Tests the case of the nozzle having runout. This is a bit of an odd case since the way we're currently handling
    # camera calibration involves first doing a manual nozzle offset calibration followed immediately by the camera
    # position calibration, with _no rotation_ in between. This should mean that any runout doesn't matter, as the
    # nozzle was never rotated between calibrations. Regardless, it's useful to understand the behavior of the
    # calibration in this circumstance.

    robot = SimulatedRobot.create_left()
    robot.lumen_.left_nozzle.runout_circle = (0, 0, 1)
    robot.lumen_.left_nozzle.runout_phase = 45

    cal = BottomCameraCalibrator(robot=robot)

    cal.step_1_seek_nozzle_to_camera_center()

    # Resulting position should be offset by the runout
    assert cal.camera_position is not None
    delta_position = robot.camera_position() - cal.camera_position
    assert delta_position.magnitude() == pytest.approx(1, rel=1e-2)

    result = cal.step_2_measure_camera_transform()

    if save_debug_image_name:
        result.annotated_image.save(save_debug_image_name)

    calculated = cal.calculated_pose
    assert calculated is not None
    # pixels per mm should be the same as without positional error, since it shouldn't affect relative distances.
    assert calculated.pixels_per_mm == pytest.approx(robot.actual_camera_pixels_per_mm(), rel=1e-3)
