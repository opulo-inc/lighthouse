# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import time

from loglady import Logger

from glimmer.cameraio import CameraName, ICameraIO
from glimmer.cameraio.types import CameraControlValues
from glimmer.common import logging
from glimmer.common.canvas2d.color import ensure_color4f, rgba_4f_to_u8_tuple
from glimmer.common.canvas2d.types import Color
from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.common.geometry.angle import AngleOrDegrees
from glimmer.common.geometry.camera_pose import CameraPose
from glimmer.common.geometry.vec2 import Vec2Like
from glimmer.common.pydantic_ext import model_replace
from glimmer.common.simple_observable_state import SimpleObservableState
from glimmer.machineio import IMotionController, MotionControllerState
from glimmer.pnp.nozzle_seeker import create_nozzle_seeker
from glimmer.vision import Annotator, VisionImage

from . import fiducial_seeker
from ._pnp_robots import NozzleOffsetCalibrationRobot, PartAlignRobot
from .calibration.nozzle_offset_calibration import NozzleOffsetCalibrator
from .errors import (
    DetectionError,
    InvalidNozzleError,
    NotCalibratedError,
    NotConnectedError,
    NotHomedError,
    NozzleAlreadyHasPartError,
    NozzleDoesntHavePartError,
    NozzleDoesntHavePartPoseError,
    PickAndPlaceError,
)
from .part_alignment import PartAligner, PartAlignmentResult
from .types import PickAndPlaceSettings, PickAndPlaceState
from .vision.fiducial_detection import FiducialDetectionFn, FiducialDetector
from .vision.nozzle_detection import NozzleDetector
from .vision.part_detection import PartDetectionFn
from .visual_seeker import VisualSeeker, VisualSeekResult


class PickAndPlace:
    def __init__(
        self,
        *,
        motion: IMotionController,
        cameraio: ICameraIO,
        settings: PickAndPlaceSettings | None = None,
    ):
        super().__init__()
        self.motion: IMotionController = motion
        self.cameraio: ICameraIO = cameraio

        self._log: Logger = logging.bind(prefix="pnp")
        self._last_move_time = time.monotonic()

        self.settings: PickAndPlaceSettings = settings if settings is not None else PickAndPlaceSettings()

        self.state, self._set_state, _, self.on_state_changed = SimpleObservableState.create(PickAndPlaceState())
        self._update_state()

        motion.on_state_changed(self._handle_motion_state_changed)

    #
    # Internals
    #

    def _update_state(self, **kwargs):
        state = model_replace(self.state(), **kwargs)

        # Derive some state from the motion controller.
        motion_state = self.motion.state()
        state.connected = motion_state.connected
        state.homed = motion_state.homed

        motion_position = motion_state.position
        state.machine_position = Vec2(motion_position["x"], motion_position["y"])

        # Derive head and nozzle positions from the machine position plus calibration and configuration.
        state.head_position = state.machine_position - state.xy_offset

        for name, nozzle in self.settings.nozzles.items():
            adjusted = state.head_position + nozzle.offset
            z = motion_position[f"z_{name}"]
            rotation = motion_position[f"r_{name}"]
            state.nozzles[name].position = Vec3(adjusted, z)
            state.nozzles[name].rotation = Angle(degrees=rotation)
            state.nozzles[name].is_vacuum_enabled = motion_state.valves[name] and motion_state.pumps[name]

        # If not connected, clear any previous calibration
        if not state.connected:
            state.homed = False
            state.xy_calibrated = False
            state.xy_offset = Vec2()

        self._set_state(state)

    def _handle_motion_state_changed(self, state: MotionControllerState):
        self._update_state()

    def _wait_for_moves_to_finish(self):
        self.motion.finish_moves()
        self._last_move_time = time.monotonic()

    def _check(self, *, connected=True, homed=False, xy_calibrated=False, nozzle: str | None = None):
        state = self.state()
        if connected and not state.connected:
            raise NotConnectedError()
        if homed and not state.homed:
            raise NotHomedError()
        if xy_calibrated and not state.xy_calibrated:
            raise NotCalibratedError()
        if nozzle is not None and nozzle not in self.settings.nozzles:
            raise InvalidNozzleError(nozzle, self.settings.nozzles)

    #
    # Movement
    #

    def is_homed(self) -> bool:
        return self.state().homed

    def is_xy_calibrated(self) -> bool:
        return self.state().xy_calibrated

    def head_position(self) -> Vec2:
        return self.state().head_position

    def nozzle_position(self, nozzle: str) -> Vec3:
        return self.state().nozzles[nozzle].position

    def nozzle_rotation(self, nozzle: str) -> Angle:
        return self.state().nozzles[nozzle].rotation

    def disable_steppers(self) -> None:
        self.motion.disable_movement()
        self.clear_homed()
        self.clear_xy_calibrated()

    def home(self) -> None:
        self._check(connected=True)
        motion = self.motion

        # TODO: It's possible to damage the machine if attempting to home without the user manually putting the heads in the
        # safe Z zone. Figure out how to handle this.

        # TODO: Handle homing errors
        motion.enable_movement()
        motion.home(["x", "y"])
        motion.home(["z"])
        motion.safe_z()

        # Reset rotational axes, since they could be left at a random value by previous usage.
        motion.move({f"r_{name}": 0 for name in self.settings.nozzles})

        self._wait_for_moves_to_finish()

        self._update_state(
            xy_calibrated=False,
            xy_offset=Vec2(),
        )

    def set_homed(self) -> None:
        self.motion.set_homed(["x", "y", "z"])
        self._update_state()

    def clear_homed(self) -> None:
        self.motion.clear_homed(["x", "y", "z"])
        self._update_state()

    def move_xy_uncalibrated(
        self,
        x: float,
        y: float,
        *,
        safe_z: bool = True,
    ) -> Vec2:
        motion = self.motion
        dest = Vec2(x, y)

        self._check(homed=True)

        if safe_z:
            motion.safe_z()

        # TODO: Calls to motion are blocking. We might consider making this async.
        motion.move(axes=dict(x=dest.x, y=dest.y))

        self._wait_for_moves_to_finish()

        self._update_state(machine_position=dest)

        return dest

    def move_xy(
        self,
        x: float,
        y: float,
        *,
        safe_z: bool = True,
    ) -> Vec2:
        self._check(xy_calibrated=True)

        destination = Vec2(x, y)
        adjusted = destination + self.state().xy_offset

        self.move_xy_uncalibrated(
            *adjusted,
            safe_z=safe_z,
        )

        return destination

    def move_xy_relative(
        self,
        x: float = 0,
        y: float = 0,
        *,
        safe_z: bool = True,
    ) -> Vec2:
        dst = self.state().head_position + Vec2(x, y)
        return self.move_xy(
            *dst,
            safe_z=safe_z,
        )

    def move_safe_z(self):
        self._check(homed=True)
        self.motion.safe_z()
        self._wait_for_moves_to_finish()
        self._update_state()

    def move_nozzle_xy(
        self,
        nozzle: str,
        x: float,
        y: float,
        *,
        safe_z: bool = True,
    ) -> Vec2:
        self._check(nozzle=nozzle)

        destination = Vec2(x, y)
        adjusted = destination - self.settings.nozzles[nozzle].offset

        self.move_xy(
            *adjusted,
            safe_z=safe_z,
        )

        return destination

    def move_nozzle_xy_relative(
        self,
        nozzle: str,
        x: float = 0,
        y: float = 0,
        *,
        safe_z: bool = True,
    ) -> Vec2:
        self._check(nozzle=nozzle)
        dst = self.state().nozzles[nozzle].position.xy + Vec2(x, y)
        return self.move_nozzle_xy(
            nozzle,
            *dst,
            safe_z=safe_z,
        )

    def move_nozzle_z(self, nozzle: str, z: float) -> float:
        self._check(homed=True, nozzle=nozzle)

        nozzle_axis = f"z_{nozzle}"
        self.motion.move(axes={nozzle_axis: z})
        self._wait_for_moves_to_finish()

        self._update_state()
        return z

    def move_nozzle_z_relative(self, nozzle: str, z: float) -> float:
        self._check(homed=True, nozzle=nozzle)
        dst = self.state().nozzles[nozzle].position.z + z
        return self.move_nozzle_z(nozzle, dst)

    def rotate_nozzle(self, nozzle: str, rotation: AngleOrDegrees) -> Angle:
        self._check(homed=True, nozzle=nozzle)

        rotation = Angle(degrees=rotation)

        nozzle_axis = f"r_{nozzle}"
        self.motion.move(axes={nozzle_axis: rotation.degrees})
        self._wait_for_moves_to_finish()

        nozzles = self.state().nozzles
        nozzles[nozzle].rotation = rotation
        self._update_state(nozzles=nozzles)

        return nozzles[nozzle].rotation

    def rotate_nozzle_relative(self, nozzle: str, degrees: AngleOrDegrees) -> Angle:
        self._check(nozzle=nozzle)
        dst = self.state().nozzles[nozzle].rotation.degrees + Angle(degrees=degrees).degrees
        return self.rotate_nozzle(nozzle, dst)

    def move_nozzle_to_bottom_camera(self, nozzle: str):
        self.move_nozzle_xy(nozzle, *self.bottom_camera_position(), safe_z=True)

    #
    # Other physical actuators
    #

    def enable_vacuum(self, nozzle: str) -> None:
        self._check(nozzle=nozzle)
        self.motion.enable_vacuum(nozzle)

    def disable_vacuum(self, nozzle: str) -> None:
        self._check(nozzle=nozzle)
        self.motion.disable_vacuum(nozzle)

    #
    # Vision
    #

    def bottom_camera_pose(self) -> CameraPose:
        return self.settings.bottom_camera.pose()

    def bottom_camera_position(self) -> Vec2:
        return self.settings.bottom_camera.position

    def top_camera_pose(self) -> CameraPose:
        return self.settings.top_camera.pose().with_position(self.state().head_position)

    def set_camera_lights(self, camera: CameraName, color: Color):
        color_u8 = rgba_4f_to_u8_tuple(*ensure_color4f(color))
        self.motion.set_light(camera, *color_u8)

    def set_camera_exposure(self, camera: CameraName, exposure_time: int):
        controls = CameraControlValues(exposure_time=exposure_time)
        self.cameraio.set_camera_controls(camera, controls)

    def capture_image(
        self,
        camera: CameraName,
        *,
        settle_time: float | None = None,
        save_as: str | None = None,
        annotate_pose: bool = False,
    ) -> VisionImage:
        match camera:
            case "top":
                config = self.settings.top_camera
                pose = self.top_camera_pose()
            case "bottom":
                config = self.settings.bottom_camera
                pose = self.bottom_camera_pose()
            case "vision":
                msg = "can't capture image from the virtual vision feed"
                raise ValueError(msg)

        if settle_time is None:
            settle_time = config.settle_time

        now = time.monotonic()
        remaining = (self._last_move_time + settle_time) - now

        if remaining > 0:
            self._log.info(f"waiting {remaining:0.2f}s for camera to settle...")
            time.sleep(remaining)

        image = VisionImage(
            self.cameraio.take_snapshot(camera),
            camera_pose=pose,
        )

        if annotate_pose:
            ann = Annotator(image)
            ann.draw_camera_pose()
            image = VisionImage(ann)

        if save_as is not None:
            image.save(save_as)

        return image

    #
    # Vision-directed movement
    #

    def seek_fiducial(
        self,
        expected_position: Vec2,
        *,
        diameter: float = 1,
        margin: float = 0.25,
        light_sensitivity: float = 0.5,
        uncalibrated_move: bool = False,
        iterations: int = 4,
    ) -> VisualSeekResult:
        detector = FiducialDetector(
            diameter_mm=diameter,
            margin=margin,
            light_sensitivity=light_sensitivity,
        )

        seeker = self.create_fiducial_seeker(
            uncalibrated_move=uncalibrated_move,
            detection_fn=detector,
        )

        return seeker.seek(starting_position=expected_position, iterations=iterations)

    def create_fiducial_seeker(
        self,
        *,
        detection_fn: FiducialDetectionFn | None = None,
        uncalibrated_move: bool = False,
    ) -> VisualSeeker:
        def move_fn(x: float, y: float):
            if uncalibrated_move:
                self.move_xy_uncalibrated(x, y, safe_z=True)
            else:
                self.move_xy(x, y, safe_z=True)

        def capture_fn() -> VisionImage:
            return self.capture_image("top")

        if detection_fn is None:
            detection_fn = FiducialDetector()

        return fiducial_seeker.create_fiducial_seeker(
            move_fn=move_fn,
            capture_image_fn=capture_fn,
            detection_fn=detection_fn,
        )

    #
    # Calibration
    #

    def _machine_position(self):
        motion_position = self.motion.state().position
        return Vec2(motion_position["x"], motion_position["y"])

    def calibrate_xy(self, *, use_current_position: bool = False, iterations: int = 5) -> VisualSeekResult:
        self._check(connected=True)

        nominal_position = self.settings.homing_fiducial_position
        starting_position = nominal_position if not use_current_position else self._machine_position()

        self._log.info(
            "calibrating xy via homing fiducial",
            nominal_position=nominal_position,
            starting_position=starting_position,
        )

        self.clear_xy_calibrated()

        if not self.state().homed:
            self._log.info("machine must be mechanically homed before seeking fiducial")
            self.home()

        try:
            result = self.measure_visual_home_fiducial(
                starting_position=starting_position,
                iterations=iterations,
            )

        except DetectionError as err:
            self._log.error(f"unable to calibrate xy, failed to find homing fiducial: {err.message}")
            raise
        except PickAndPlaceError as err:
            self._log.error(f"unable to calibrate xy, encountered unexpected error: {err.message}")
            raise

        machine_position = self._machine_position()

        self._log.success(
            "measured homing fiducial",
            machine_position=machine_position,
            refined_position=result.final_position,
            total_motion=result.total_motion,
        )
        self.save_visual_home_position(machine_position)

        return result

    def measure_visual_home_fiducial(
        self,
        starting_position: Vec2Like | None = None,
        *,
        diameter: float = 1,
        margin: float = 0.25,
        light_sensitivity: float = 0.5,
        iterations: int = 5,
    ) -> VisualSeekResult:
        nominal_position = self.settings.homing_fiducial_position
        starting_position = Vec2(starting_position if starting_position is not None else nominal_position)
        return self.seek_fiducial(
            expected_position=starting_position,
            uncalibrated_move=True,
            diameter=diameter,
            margin=margin,
            light_sensitivity=light_sensitivity,
            iterations=iterations,
        )

    def save_visual_home_position(self, xy: Vec2Like | None = None):
        nominal_position = self.settings.homing_fiducial_position
        machine_position = Vec2(xy) if xy is not None else self._machine_position()
        offset = machine_position - nominal_position

        self._update_state(xy_offset=offset, xy_calibrated=True)

        self._log.success(
            "set visual home position",
            xy_offset=offset,
            nominal_position=nominal_position,
            machine_position=machine_position,
        )

    def set_xy_calibrated(self, *, offset: Vec2Like | None = None) -> None:
        offset = Vec2(offset if offset is not None else self.state().xy_offset)
        self._update_state(xy_calibrated=True)

    def clear_xy_calibrated(self) -> None:
        self._update_state(xy_calibrated=False)

    def calibrate_nozzle_offset(self, nozzle: str, *, use_current_position: bool = False) -> VisualSeekResult:
        """Calibrates the given nozzle using the bottom camera.

        The accuracy of this depends on the bottom camera having a very precise position calibrated.
        """
        self._check(nozzle=nozzle, homed=True, xy_calibrated=True)

        if use_current_position:
            # TODO: This is kinda gross, but it works for now. Ideally we could pass this to the robot.
            rough_offset = self.bottom_camera_position() - self.head_position()
            self.settings.nozzles[nozzle].offset = rough_offset

        robot = NozzleOffsetCalibrationRobot(pnp=self, nozzle=nozzle)
        rough_offset = robot.nozzle_offset()

        detector = NozzleDetector()
        calibrator = NozzleOffsetCalibrator(robot=robot, nozzle_detector=detector)

        self._log.info(
            f"calibrating {nozzle} nozzle offset using the bottom camera",
            rough_offset=rough_offset,
        )

        try:
            calibrator.step_1_clear_rotational_motion()
            calibrator.step_2_seek_nozzle_to_camera_center()
            calibrator.step_3_apply_results()

        except DetectionError as err:
            self._log.error(f"unable to calibrate nozzle offset, failed to find nozzle tip: {err.message}")
            raise

        except PickAndPlaceError as err:
            self._log.error(f"unable to calibrate nozzle offset, encountered unexpected error: {err.message}")
            raise

        offset = self.settings.nozzles[nozzle].offset

        self._log.success(f"calibrated {nozzle} nozzle offset", saved_offset=offset)

        # TODO: These offsets should really be stored in the state instead of the settings. This calls _update_state()
        # so that the nozzle positions can be re-calculated.
        self._update_state()

        return calibrator.result

    def clear_nozzle_rotation(self, nozzle: str):
        # Move the nozzle through its whole range of motion (-180° to 180°) to work out any issues with the pneumatic
        # lines causing step skipping, then reset its rotation to 0°.
        self.rotate_nozzle(nozzle, 180)
        self.rotate_nozzle(nozzle, 180)
        self.rotate_nozzle(nozzle, 0)

    def measure_nozzle(
        self,
        starting_position: Vec2Like,
        *,
        light_sensitivity: float = 0.5,
        iterations: int = 3,
    ):
        """NOTE: positions are *head* positions, not nozzle positions"""

        def move_fn(x: float, y: float):
            self.move_xy(x, y, safe_z=True)

        def capture_fn() -> VisionImage:
            return self.capture_image("bottom")

        detector = NozzleDetector(
            light_sensitivity=light_sensitivity,
            # TODO: Wire up additional options
        )
        seeker = create_nozzle_seeker(
            move_fn=move_fn,
            capture_image_fn=capture_fn,
            detection_fn=detector,
        )

        return seeker.seek(starting_position=Vec2(starting_position), iterations=iterations)

    def save_nozzle_xy_offset(self, nozzle: str, offset: Vec2):
        # TODO: This currently directly modifies the settings, which do *not* get saved automatically. If this is
        # transient state, it should be applied elsewhere. If it's permanent, it should be saved.
        nozzle_settings = self.settings.nozzles[nozzle]
        nozzle_settings.offset = offset
        self._update_state()

    #
    # Part-manipulation functionality - picking, aligning, placing, etc.
    #

    def has_part(self, nozzle: str) -> bool:
        self._check(nozzle=nozzle)
        return self.state().nozzles[nozzle].has_part

    def set_has_part(self, nozzle: str):
        self._check(nozzle=nozzle)
        nozzles = self.state().nozzles
        nozzle_ = nozzles[nozzle]
        nozzle_.has_part = True
        nozzle_.part_offset = Vec2()
        nozzle_.part_rotation = Angle()
        nozzle_.has_part_pose = False
        self._update_state(nozzles=nozzles)

    def clear_part(self, nozzle: str):
        """Clears the has_part and has_part_pose state on the nozzle.

        This is called by `place_part()`, `discard_part()`, etc., it's rarely necessary to call it manually.
        """
        nozzles = self.state().nozzles
        nozzle_ = nozzles[nozzle]
        nozzle_.has_part = False
        nozzle_.part_offset = Vec2()
        nozzle_.part_rotation = Angle()
        nozzle_.has_part_pose = False
        self._update_state(nozzles=nozzles)

    def get_part_pose(self, nozzle: str) -> tuple[Vec2, Angle] | None:
        nozzles = self.state().nozzles
        nozzle_ = nozzles[nozzle]
        if not nozzle_.has_part_pose:
            return None

        return nozzle_.part_offset, nozzle_.part_rotation

    def has_part_pose(self, nozzle: str) -> bool:
        """True if the nozzle has a posed (aligned) part."""
        self._check(nozzle=nozzle)
        return self.state().nozzles[nozzle].has_part_pose

    def clear_part_pose(self, *, nozzle: str):
        """Clears any part pose state on the nozzle.

        This is called by `place_part()`, `discard_part()`, etc., it's rarely necessary to call it manually."""
        nozzles = self.state().nozzles
        nozzle_ = nozzles[nozzle]
        nozzle_.part_offset = Vec2()
        nozzle_.part_rotation = Angle()
        nozzle_.has_part_pose = False
        self._update_state(nozzles=nozzles)

    def set_part_pose(self, *, nozzle: str, offset: Vec2Like, rotation: AngleOrDegrees):
        """Sets the current part pose given the overall offset and rotation.

        This is called by `align_part()` and `capture_part_pose()`, it's rarely necessary to call it manually.
        """
        nozzles = self.state().nozzles
        nozzle_ = nozzles[nozzle]
        nozzle_.part_offset = Vec2(offset)
        nozzle_.part_rotation = Angle(degrees=rotation)
        nozzle_.has_part_pose = True

        self._update_state(nozzles=nozzles)

    def capture_aligned_part_pose(self, *, nozzle: str):
        """Stores the current part pose based on the part's pose relative to the bottom camera.

        This is called by `align_part()`, it's rarely necessary to call it manually.
        """
        bottom_camera_xy = self.bottom_camera_position()
        head_xy = self.head_position()
        offset = bottom_camera_xy - head_xy
        rotation = self.nozzle_rotation(nozzle)

        self._log.success(
            "captured aligned part pose",
            bottom_camera_xy=bottom_camera_xy,
            head_xy=head_xy,
            offset=offset,
            rotation=rotation,
        )

        self.set_part_pose(nozzle=nozzle, offset=offset, rotation=rotation)

    def capture_unaligned_part_pose(self, *, nozzle: str):
        """Stores the current part pose based solely on the nozzle's position and rotation."""
        offset = self.nozzle_position(nozzle).xy - self.head_position()
        rotation = self.nozzle_rotation(nozzle)
        self.set_part_pose(nozzle=nozzle, offset=offset, rotation=rotation)

    def align_part(
        self,
        *,
        nozzle: str,
        detector: PartDetectionFn,
        target_rotation: AngleOrDegrees,
        initial_rotation: AngleOrDegrees = 0,
        z_offset: float = 0,
        iterations: int = 3,
        angular_tolerance: AngleOrDegrees = 0.2,
        linear_tolerance: float = 0.05,
    ) -> PartAlignmentResult:
        self.clear_part_pose(nozzle=nozzle)

        aligner = self.create_part_aligner(nozzle=nozzle, detector=detector, z_offset=z_offset)

        result = aligner.align(
            target_rotation=target_rotation,
            initial_rotation=initial_rotation,
            iterations=iterations,
            angular_tolerance=angular_tolerance,
            linear_tolerance=linear_tolerance,
        )

        self.capture_aligned_part_pose(nozzle=nozzle)

        return result

    def create_part_aligner(
        self,
        *,
        nozzle: str,
        detector: PartDetectionFn,
        z_offset: float = 0,
    ) -> PartAligner:
        robot = PartAlignRobot(pnp=self, nozzle=nozzle, z_offset=z_offset)

        return PartAligner(
            robot=robot,
            detector=detector,
        )

    def move_part_xy(
        self,
        nozzle: str,
        x: float,
        y: float,
        *,
        safe_z: bool = True,
    ) -> Vec2:
        """Moves a **posed** (aligned) part to the given coordinates in world space."""
        self._check(nozzle=nozzle)

        if not self.has_part_pose(nozzle):
            raise NozzleDoesntHavePartPoseError(nozzle=nozzle)

        nozzle_ = self.state().nozzles[nozzle]
        part_offset = nozzle_.part_offset

        destination = Vec2(x, y)
        adjusted = destination - part_offset

        self._log.debug(
            "moving relative to captured part",
            nozzle=nozzle,
            part_offset=part_offset,
            destination=destination,
            adjust=adjusted,
        )

        self.move_xy(
            *adjusted,
            safe_z=safe_z,
        )

        return destination

    def pick_part(self, nozzle: str, x: float, y: float, z: float) -> None:
        """Picks a part from the given world space coordinates."""
        self._check(nozzle=nozzle)

        if self.state().nozzles[nozzle].has_part:
            raise NozzleAlreadyHasPartError(nozzle)

        self.move_safe_z()
        self.rotate_nozzle(nozzle, 0)
        self.move_nozzle_xy(nozzle, x, y, safe_z=False)
        self.move_nozzle_z(nozzle, z)
        self.enable_vacuum(nozzle)

        time.sleep(self.settings.pick_dwell_time)

        self.move_safe_z()

        self.set_has_part(nozzle)

    def place_posed_part(self, nozzle: str, x: float, y: float, z: float) -> None:
        """Places a posed (aligned) part at the given world space coordinates."""
        self._check(nozzle=nozzle)

        if not self.has_part(nozzle):
            raise NozzleDoesntHavePartError(nozzle)

        if not self.has_part_pose(nozzle):
            raise NozzleDoesntHavePartPoseError(nozzle=nozzle)

        self.move_part_xy(nozzle, x, y, safe_z=True)
        self.move_nozzle_z(nozzle, z)
        self.disable_vacuum(nozzle)

        time.sleep(self.settings.place_dwell_time)

        self.move_safe_z()
        self.rotate_nozzle(nozzle, 0)

        self.clear_part(nozzle)

    def place_part(self, nozzle: str, x: float, y: float, z: float, rotation: AngleOrDegrees = 0) -> None:
        self._check(nozzle=nozzle)

        if not self.has_part(nozzle):
            raise NozzleDoesntHavePartError(nozzle)

        self.move_nozzle_xy(nozzle, x, y, safe_z=True)
        self.rotate_nozzle(nozzle, rotation)
        self.move_nozzle_z(nozzle, z)
        self.disable_vacuum(nozzle)

        time.sleep(self.settings.place_dwell_time)

        self.move_safe_z()
        self.rotate_nozzle(nozzle, 0)

        self.clear_part(nozzle)

    def discard_part(self, nozzle: str) -> None:
        self._check(nozzle=nozzle)

        position = self.settings.discard_position

        self.move_nozzle_xy(nozzle, *position)
        self.disable_vacuum(nozzle)

        self.clear_part(nozzle)
