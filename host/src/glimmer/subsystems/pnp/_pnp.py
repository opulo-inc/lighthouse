# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import time

from glimmer.common import logging
from glimmer.common.events import Event
from glimmer.common.math import Vec2D
from glimmer.common.math.angle import Angle
from glimmer.common.math.vec3d import Vec3D
from glimmer.common.pydantic import model_replace
from glimmer.common.result import Err, Ok, Result, is_err
from glimmer.common.simple_observable_state import SimpleObservableState
from glimmer.subsystems import vision
from glimmer.subsystems.vision.fiducial_detection import (
    FiducialMeasurement,
    ImageAnnotations,
    annotate_fiducials,
    detect_fiducials,
)

from ._types import (
    InvalidActionError,
    InvalidStateError,
    IPickAndPlaceIO,
    PickAndPlaceConfig,
    PickAndPlaceError,
    PickAndPlaceState,
)


class PickAndPlace:
    config: PickAndPlaceConfig
    on_state_changed: Event[PickAndPlaceState]
    io: IPickAndPlaceIO

    def __init__(self, *, io: IPickAndPlaceIO):
        super().__init__()
        self.io = io
        self.config = PickAndPlaceConfig()
        self.state, self._set_state, _, self.on_state_changed = SimpleObservableState.create(PickAndPlaceState())

    def _update_state(self, **kwargs):
        state = model_replace(self.state(), **kwargs)

        state.head_location = state.machine_location - state.xy_offset

        for name, offset in self.config.nozzle_offsets.items():
            adjusted = state.head_location + offset
            location = state.nozzles[name].location
            state.nozzles[name].location = Vec3D(*adjusted, location.z)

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

    def uncalibrated_move(self, x: float, y: float, *, safe_z: bool = True):
        io = self.io
        config = self.config
        state = self.state()
        destination = Vec2D(x, y)

        if is_err(err := state.check_homed()):
            return err

        io.apply_velocity_and_acceleration(config.velocity_mm_s, config.acceleration_mm_s2)

        # TODO: Should motion handle this?
        destination = config.axes_limits.constrain_point(destination)

        if safe_z:
            io.move_safe_z()

        io.move_xy(*destination)

        # Note: this is blocking. We might consider making this async.
        io.finish_moves()

        self._update_state(machine_location=destination)

        return Ok(destination)

    def move(self, x: float, y: float, *, safe_z: bool = True) -> Result[Vec2D, PickAndPlaceError]:
        result = self.state().check_xy_calibrated()
        if is_err(result):
            return result

        destination = Vec2D(x, y)
        offset = result.unwrap()
        destination = destination + offset

        result = self.uncalibrated_move(*destination, safe_z=safe_z)

        return result

    def _check_valid_nozzle(self, nozzle: str) -> Result[None, InvalidActionError]:
        if nozzle not in self.config.nozzle_offsets:
            return Err(
                InvalidActionError(
                    f"nozzle must be one of {', '.join(self.config.nozzle_offsets.keys())}, got {nozzle}"
                )
            )
        return Ok()

    def move_nozzle(self, nozzle: str, x: float, y: float, *, safe_z: bool = True) -> Result[Vec2D, PickAndPlaceError]:
        if is_err(err := self._check_valid_nozzle(nozzle)):
            return err

        destination = Vec2D(x, y)
        destination = destination - self.config.nozzle_offsets[nozzle]

        return self.move(*destination, safe_z=safe_z)

    def move_nozzle_z(self, nozzle: str, z: float) -> Result[float, PickAndPlaceError]:
        if is_err(err := self.state().check_connected()):
            return err
        if is_err(err := self._check_valid_nozzle(nozzle)):
            return err

        self.io.move_nozzle_z(nozzle, z)
        self.io.finish_moves()

        nozzles = self.state().nozzles
        nozzles[nozzle].location = Vec3D(*nozzles[nozzle].location.xy, z)
        self._update_state(nozzles=nozzles)

        return Ok(z)

    def rotate_nozzle(self, nozzle: str, angle: Angle) -> Result[Angle, PickAndPlaceError]:
        if is_err(err := self.state().check_connected()):
            return err
        if is_err(err := self._check_valid_nozzle(nozzle)):
            return err

        self.io.rotate_nozzle(nozzle, angle)
        self.io.finish_moves()

        nozzles = self.state().nozzles
        nozzles[nozzle].rotation = angle
        self._update_state(nozzles=nozzles)

        return Ok(angle)

    def home(self) -> Result[None, PickAndPlaceError]:
        if is_err(err := self.state().check_connected()):
            return err

        # TODO: It's possible to damage the machine if attempting to home without the user manually putting the heads in the
        # safe Z zone. Figure out how to handle this.

        # TODO: Handle homing errors
        self.io.home_xy()
        self.io.home_z()
        self.io.move_safe_z()
        self.io.finish_moves()

        self._update_state(
            homed=True,
            xy_calibrated=False,
            xy_offset=Vec2D(0, 0),
            head_location=Vec2D(0, 0),
        )

        return Ok()

    def calibrate_xy(self) -> Result[Vec2D, PickAndPlaceError]:
        if is_err(err := self.state().check_connected()):
            return err
        if not self.state().homed and is_err(err := self.home()):
            return err

        self._update_state(xy_calibrated=False, xy_offset=Vec2D(0, 0))

        found = False
        ppmm = self.config.top_camera_ppmm
        expected_position = measurement_position = self.config.homing_fiducial_location

        for _ in range(3):
            err = self.uncalibrated_move(*measurement_position, safe_z=True)
            if is_err(err):
                return err

            # TODO: This waits for the camera to settle, maybe this should be moved elsewhere?
            time.sleep(0.2)

            # TODO: Handle snapshot error
            snapshot = self.io.get_top_camera_snapshot()

            result = self.measure_fiducial(
                snapshot=snapshot,
                diameter=1.0,
                margin=0.25,
                ppmm=ppmm,
            )
            if is_err(result):
                return result

            measurement = result.unwrap()
            offset = Vec2D(measurement.x, measurement.y)
            measurement_position += offset
            logging.info("measured fiducial", offset=offset)
            found = True

        if not found:
            return Err(PickAndPlaceError("couldn't calibrate home, fiducial not found"))

        overall_offset = measurement_position - expected_position
        self._update_state(xy_offset=overall_offset, xy_calibrated=True)

        # Perform one final movement to the expected location.
        err = self.move(*expected_position, safe_z=True)
        if is_err(err):
            return err

        logging.success(
            "measured homing fiducial and calibrated x/y",
            expected=expected_position,
            measured=measurement_position,
            offset=overall_offset,
        )

        return Ok(overall_offset)

    def measure_fiducial(
        self,
        *,
        snapshot: bytes,
        diameter: float,
        margin: float,
        ppmm: float,
    ) -> Result[FiducialMeasurement, PickAndPlaceError]:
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
            return Err(PickAndPlaceError("couldn't find fiducial"))

        draw = ImageAnnotations(src)
        draw.draw_grid(spacing=ppmm)
        draw.draw_crosshairs()
        annotated = annotate_fiducials(draw, fids)
        annotated.save("snapshot-annotated.jpg")

        return Ok(fids[0])

    def enable_vacuum(self, nozzle: str) -> Result[None, PickAndPlaceError]:
        if is_err(err := self._check_valid_nozzle(nozzle)):
            return err

        self.io.enable_vacuum(nozzle)

        return Ok()

    def disable_vacuum(self, nozzle: str) -> Result[None, PickAndPlaceError]:
        if is_err(err := self._check_valid_nozzle(nozzle)):
            return err

        self.io.disable_vacuum(nozzle)

        return Ok()

    def pick(self, nozzle: str, x: float, y: float, z: float):
        if is_err(err := self._check_valid_nozzle(nozzle)):
            return err

        if self.state().nozzles[nozzle].has_part:
            return Err(InvalidStateError(f"Nozzle {nozzle} already has a part"))

        if is_err(err := self.rotate_nozzle(nozzle, Angle.from_degrees(0))):
            return err

        if is_err(err := self.move_nozzle(nozzle, x, y, safe_z=True)):
            return err

        if is_err(err := self.move_nozzle_z(nozzle, z)):
            return err

        if is_err(err := self.enable_vacuum(nozzle)):
            return err

        # TODO: Should this lift the nozzle?

        nozzles = self.state().nozzles
        nozzles[nozzle].has_part = True
        self._update_state(nozzles=nozzles)

        return Ok()

    def place(self, nozzle: str, x: float, y: float, z: float, rotation: Angle):
        if is_err(err := self._check_valid_nozzle(nozzle)):
            return err

        if not self.state().nozzles[nozzle].has_part:
            return Err(InvalidStateError(f"Nozzle {nozzle} does not have a part"))

        if is_err(err := self.rotate_nozzle(nozzle, rotation)):
            return err

        if is_err(err := self.move_nozzle(nozzle, x, y, safe_z=True)):
            return err

        if is_err(err := self.move_nozzle_z(nozzle, z)):
            return err

        if is_err(err := self.disable_vacuum(nozzle)):
            return err

        # TODO: Should this lift the nozzle?

        nozzles = self.state().nozzles
        nozzles[nozzle].has_part = False
        self._update_state(nozzles=nozzles)

        return Ok()

    def discard(self, nozzle: str):
        if is_err(err := self._check_valid_nozzle(nozzle)):
            return err

        location = self.config.discard_location

        if is_err(err := self.move_nozzle(nozzle, *location)):
            return err

        if is_err(err := self.disable_vacuum(nozzle)):
            return err

        nozzles = self.state().nozzles
        nozzles[nozzle].has_part = False
        self._update_state(nozzles=nozzles)

        return Ok()
