# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pydantic

from glimmer.common.math import Vec2D, Vec3D
from glimmer.common.result import Err, Ok, Result, any_err, is_err, is_ok

from ._calibrate import ICalibrator
from ._measure import IMeasurer
from ._move import IMover, MoveError


class PickAndPlaceState(pydantic.BaseModel):
    is_connected: bool = False
    is_homed: bool = False
    is_xy_calibrated: bool = False

    has_part: bool = False


class PickAndPlaceConfig(pydantic.BaseModel):
    homing_fiducial_location: Vec2D = Vec2D(0, 0)
    nozzle_offsets: tuple[Vec2D, Vec2D] = (Vec2D(0, 0), Vec2D(0, 0))


class PickAndPlace:
    config: PickAndPlaceConfig
    state: PickAndPlaceState
    mover: IMover
    measurer: IMeasurer
    calibrator: ICalibrator

    def __init__(self, mover: IMover, measurer: IMeasurer, calibrator: ICalibrator):
        super().__init__()
        self.config = PickAndPlaceConfig()
        self.state = PickAndPlaceState()
        self.mover = mover
        self.measurer = measurer
        self.calibrator = calibrator

    def _check_connected(self):
        if not self.state.is_connected:
            return Err(InvalidStateError("Not connected"))
        return Ok()

    def _check_xy_calibrated(self):
        if not self.state.is_xy_calibrated:
            return Err(InvalidStateError("X/Y not calibrated"))
        return Ok()

    def handle_machine_connected(self):
        self.state.is_connected = True

    def handle_machine_disconnected(self):
        self.state.is_connected = False
        self.state.is_homed = False
        self.state.is_xy_calibrated = False

    def move(self, destination: Vec3D, *, safe_z: bool = True) -> Result[Vec3D, PickAndPlaceError | MoveError]:
        if (err := any_err(self._check_connected(), self._check_xy_calibrated())) is not None:
            return err

        result = self.mover.perform_move(destination=destination, safe_z=safe_z)

        return result

    def move_camera(self, destination: Vec2D) -> Result[Vec2D, PickAndPlaceError | MoveError]:
        dest = Vec3D(destination.x, destination.y, self.mover.config.safe_z)

        # TODO: Should this preserve current z?
        result = self.move(dest, safe_z=True)

        if is_err(result):
            return result

        return Ok(result.unwrap().xy)

    def move_nozzle(self, which: int, destination: Vec3D, *, safe_z: bool = True):
        if which >= len(self.config.nozzle_offsets):
            return Err(PickAndPlaceError(f"Invalid nozzle {which}"))

        dest = destination + self.config.nozzle_offsets[which]

        return self.move(dest, safe_z=safe_z)

    def calibrate_home(self):
        if (err := any_err(self._check_connected())) is not None:
            return err

        result = self.mover.perform_home()

        if is_ok(result):
            self.state.is_homed = True

        return result

    def calibrate_xy(self):
        if (err := any_err(self._check_connected())) is not None:
            return err

        if is_err(err := self.mover.perform_home_if_needed()):
            return err

        result = self.calibrator.perform_xy_calibration(self.config.homing_fiducial_location)

        if is_ok(result):
            offset = result.unwrap()
            self.state.is_homed = True
            self.mover.state.xy_offset = offset
            self.state.is_xy_calibrated = True
        else:
            self.mover.state.xy_offset = None
            self.state.is_xy_calibrated = False

        return result


class PickAndPlaceError(Exception):
    pass


class InvalidStateError(PickAndPlaceError):
    pass
