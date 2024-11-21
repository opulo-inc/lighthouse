# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import time

from glimmer import vision
from glimmer.common import logging
from glimmer.common.math import Vec2D
from glimmer.common.math.angle import Angle
from glimmer.common.math.vec3d import Vec3D
from glimmer.common.pydantic import model_replace
from glimmer.common.simple_observable_state import SimpleObservableState
from glimmer.machineio.motion_controller import IMotionController, MotionControllerState
from glimmer.vision.fiducial_detection import (
    FiducialMeasurement,
    ImageAnnotations,
    annotate_fiducials,
    detect_fiducials,
)

from .errors import (
    FiducialNotFoundError,
    HomingFiducialNotFoundError,
    InvalidNozzleError,
    MeasurementError,
    NotCalibratedError,
    NotConnectedError,
    NotHomedError,
    NozzleAlreadyHasPartError,
    NozzleDoesntHavePartError,
)
from .types import ICameraIO, PickAndPlaceConfig, PickAndPlaceState


class PickAndPlace:
    def __init__(self, *, motion: IMotionController, cameraio: ICameraIO):
        super().__init__()
        self.motion = motion
        self.cameraio = cameraio
        self.config = PickAndPlaceConfig()

        self.state, self._set_state, _, self.on_state_changed = SimpleObservableState.create(PickAndPlaceState())
        self._update_state()

        motion.on_state_changed(self._handle_motion_state_changed)

    def _update_state(self, **kwargs):
        state = model_replace(self.state(), **kwargs)

        # Derive some state from the motion controller.
        motion_state = self.motion.state()
        state.homed = motion_state.homed

        motion_position = motion_state.position
        state.machine_location = Vec2D(motion_position["x"], motion_position["y"])

        # Derive head and nozzle locations from the machine location plus calibration and configuration.
        state.head_location = state.machine_location - state.xy_offset

        for name, nozzle in self.config.nozzles.items():
            adjusted = state.head_location + nozzle.offset
            z = motion_position[f"z_{name}"]
            rotation = motion_position[f"r_{name}"]
            state.nozzles[name].location = Vec3D(*adjusted, z)
            state.nozzles[name].rotation = Angle.from_degrees(rotation)

        self._set_state(state)

    def handle_machine_connected(self):
        self._update_state(connected=True)

    def handle_machine_disconnected(self):
        self._update_state(
            connected=False,
            homed=False,
            xy_calibrated=False,
            xy_offset=Vec2D(0, 0),
            head_location=Vec2D(0, 0),
        )

    def _handle_motion_state_changed(self, state: MotionControllerState):
        self._update_state()

    def _check(self, *, connected=True, homed=False, xy_calibrated=False, nozzle: str | None = None):
        state = self.state()
        if connected and not state.connected:
            raise NotConnectedError()
        if homed and not state.homed:
            raise NotHomedError()
        if xy_calibrated and not state.xy_calibrated:
            raise NotCalibratedError()
        if nozzle is not None and nozzle not in self.config.nozzles:
            raise InvalidNozzleError(nozzle, self.config.nozzles)

    def uncalibrated_move(self, x: float, y: float, *, safe_z: bool = True) -> Vec2D:
        motion = self.motion
        config = self.config
        dest = Vec2D(x, y)

        self._check(homed=True)

        # TODO: Should motion handle this?
        dest = config.axes_limits.constrain_point(dest)

        if safe_z:
            motion.safe_z()

        # TODO: Calls to motion are blocking. We might consider making this async.
        motion.move(axes=dict(x=dest.x, y=dest.y))
        motion.finish_moves()

        self._update_state(machine_location=dest)

        return dest

    def move(self, x: float, y: float, *, safe_z: bool = True) -> Vec2D:
        self._check(xy_calibrated=True)

        destination = Vec2D(x, y)
        adjusted = destination + self.state().xy_offset

        self.uncalibrated_move(*adjusted, safe_z=safe_z)

        return destination

    def move_safe_z(self):
        self._check(homed=True)
        self.motion.safe_z()
        self.motion.finish_moves()
        self._update_state()

    def move_nozzle(self, nozzle: str, x: float, y: float, *, safe_z: bool = True) -> Vec2D:
        self._check(nozzle=nozzle)

        destination = Vec2D(x, y)
        adjusted = destination - self.config.nozzles[nozzle].offset

        self.move(*adjusted, safe_z=safe_z)

        return destination

    def move_nozzle_z(self, nozzle: str, z: float) -> float:
        self._check(homed=True, nozzle=nozzle)

        nozzle_axis = f"z_{nozzle}"
        self.motion.move(axes={nozzle_axis: z})
        self.motion.finish_moves()

        self._update_state()
        return z

    def rotate_nozzle(self, nozzle: str, degrees: float) -> Angle:
        self._check(homed=True, nozzle=nozzle)

        nozzle_axis = f"r_{nozzle}"
        self.motion.move(axes={nozzle_axis: degrees})
        self.motion.finish_moves()

        nozzles = self.state().nozzles
        nozzles[nozzle].rotation = Angle.from_degrees(degrees)
        self._update_state(nozzles=nozzles)

        return nozzles[nozzle].rotation

    def home(self) -> None:
        self._check(connected=True)
        motion = self.motion
        config = self.config

        # TODO: It's possible to damage the machine if attempting to home without the user manually putting the heads in the
        # safe Z zone. Figure out how to handle this.

        # TODO: Handle homing errors
        motion.set_movement_speed(config.velocity_mm_s, config.acceleration_mm_s2)
        motion.home(["x", "y"])
        motion.home(["z"])
        motion.safe_z()
        motion.finish_moves()

        self._update_state(
            xy_calibrated=False,
            xy_offset=Vec2D(0, 0),
        )

    def calibrate_xy(self) -> Vec2D:
        self._check(connected=True)

        if not self.state().homed:
            self.home()

        self._update_state(xy_calibrated=False, xy_offset=Vec2D(0, 0))

        found = False
        ppmm = self.config.top_camera_ppmm
        expected_position = measurement_position = self.config.homing_fiducial_location

        for _ in range(3):
            self.uncalibrated_move(*measurement_position, safe_z=True)

            # TODO: This waits for the camera to settle, maybe this should be moved elsewhere?
            time.sleep(0.2)

            # TODO: Handle snapshot error
            snapshot = self.cameraio.get_top_camera_snapshot()

            try:
                measurement = self.measure_fiducial(
                    snapshot=snapshot,
                    diameter=1.0,
                    margin=0.25,
                    ppmm=ppmm,
                )
            except MeasurementError as err:
                logging.warn("failed to measure fiducial", err=err)
                continue

            offset = Vec2D(measurement.x, measurement.y)
            measurement_position += offset
            logging.info("measured fiducial", offset=offset)
            found = True

        if not found:
            raise HomingFiducialNotFoundError()

        overall_offset = measurement_position - expected_position
        self._update_state(xy_offset=overall_offset, xy_calibrated=True)

        # Perform one final movement to the expected location.
        self.move(*expected_position, safe_z=True)

        logging.success(
            "measured homing fiducial and calibrated x/y",
            expected=expected_position,
            measured=measurement_position,
            offset=overall_offset,
        )

        return overall_offset

    def measure_fiducial(
        self,
        *,
        snapshot: bytes,
        diameter: float,
        margin: float,
        ppmm: float,
    ) -> FiducialMeasurement:
        src = vision.VisionImage.from_jpeg_bytes(snapshot)
        src.save("snapshot.jpg")

        fids = detect_fiducials(
            src,
            diameter_mm=diameter,
            ppmm=ppmm,
            margin=margin,
        )

        logging.info(f"found {len(fids)} fiducials")

        if not len(fids):
            raise FiducialNotFoundError()

        draw = ImageAnnotations(src)
        draw.draw_grid(spacing=ppmm)
        draw.draw_crosshairs()
        annotated = annotate_fiducials(draw, fids)
        annotated.save("snapshot-annotated.jpg")

        return fids[0]

    def enable_vacuum(self, nozzle: str) -> None:
        self._check(nozzle=nozzle)
        self.motion.enable_vacuum(nozzle)

    def disable_vacuum(self, nozzle: str) -> None:
        self._check(nozzle=nozzle)
        self.motion.disable_vacuum(nozzle)

    def pick(self, nozzle: str, x: float, y: float, z: float) -> None:
        self._check(nozzle=nozzle)

        if self.state().nozzles[nozzle].has_part:
            raise NozzleAlreadyHasPartError(nozzle)

        self.move_safe_z()
        self.rotate_nozzle(nozzle, 0)
        self.move_nozzle(nozzle, x, y, safe_z=False)
        self.move_nozzle_z(nozzle, z)
        self.enable_vacuum(nozzle)
        self.move_safe_z()

        nozzles = self.state().nozzles
        nozzles[nozzle].has_part = True
        self._update_state(nozzles=nozzles)

    def place(self, nozzle: str, x: float, y: float, z: float, rotation_degrees: float) -> None:
        self._check(nozzle=nozzle)

        if not self.state().nozzles[nozzle].has_part:
            raise NozzleDoesntHavePartError(nozzle)

        self.move_safe_z()
        self.rotate_nozzle(nozzle, rotation_degrees)
        self.move_nozzle(nozzle, x, y, safe_z=False)
        self.move_nozzle_z(nozzle, z)
        self.disable_vacuum(nozzle)
        self.move_safe_z()
        self.rotate_nozzle(nozzle, 0)

        nozzles = self.state().nozzles
        nozzles[nozzle].has_part = False
        self._update_state(nozzles=nozzles)

    def discard(self, nozzle: str) -> None:
        self._check(nozzle=nozzle)

        location = self.config.discard_location

        self.move_nozzle(nozzle, *location)
        self.disable_vacuum(nozzle)

        nozzles = self.state().nozzles
        nozzles[nozzle].has_part = False
        self._update_state(nozzles=nozzles)
