# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pydantic

from glimmer.common.math import Vec2D, Vec3D
from glimmer.common.math.angle import Angle
from glimmer.common.result import Err, Ok, Result, any_err, is_err, is_ok

from ._calibrate import ICalibrator
from ._measure import IMeasurer
from ._move import IMover, MoveError
from ._pneumatics import IPneumatics


class PickAndPlaceState(pydantic.BaseModel):
    is_connected: bool = False
    is_homed: bool = False
    is_xy_calibrated: bool = False
    nozzle_has_part: list[bool] = pydantic.Field(default_factory=lambda: [False, False])


class PickAndPlaceConfig(pydantic.BaseModel):
    homing_fiducial_location: Vec2D = Vec2D("218.198", "187.419")
    discard_location: Vec3D = Vec3D(0, 0, 0)
    nozzle_offsets: list[Vec2D] = pydantic.Field(default_factory=lambda: [Vec2D("-22.811", "-73.162"), Vec2D(0, 0)])


class PickAndPlace:
    config: PickAndPlaceConfig
    state: PickAndPlaceState
    mover: IMover
    pneumatics: IPneumatics
    measurer: IMeasurer
    calibrator: ICalibrator

    def __init__(self, *, mover: IMover, pneumatics: IPneumatics, measurer: IMeasurer, calibrator: ICalibrator):
        super().__init__()
        self.config = PickAndPlaceConfig()
        self.state = PickAndPlaceState()
        self.mover = mover
        self.pneumatics = pneumatics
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

    def _check_nozzle_index(self, index: int):
        num_nozzles = len(self.config.nozzle_offsets)
        if index >= num_nozzles:
            return Err(InvalidActionError(f"nozzle {index} must be less than {num_nozzles}"))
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

    def move_nozzle(self, nozzle: int, destination: Vec3D, *, safe_z: bool = True):
        if is_err(err := self._check_nozzle_index(nozzle)):
            return err

        dest = destination - self.config.nozzle_offsets[nozzle]

        return self.move(dest, safe_z=safe_z)

    def rotate_nozzle(self, nozzle: int, angle: Angle):
        if is_err(err := self._check_nozzle_index(nozzle)):
            return err

        # TODO: I don't like this.
        if nozzle == 0:
            result = self.mover.perform_rotation(a=angle)
        else:
            result = self.mover.perform_rotation(b=angle)

        return result

    def calibrate_home(self):
        if is_err(err := self._check_connected()):
            return err

        result = self.mover.perform_home()

        if is_ok(result):
            self.state.is_homed = True

        return result

    def calibrate_xy(self):
        if is_err(err := self._check_connected()):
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

    def pick(self, nozzle: int, location: Vec3D):
        if is_err(err := self._check_nozzle_index(nozzle)):
            return err

        if self.state.nozzle_has_part[nozzle]:
            return Err(InvalidStateError(f"Nozzle {nozzle} already has a part"))

        if is_err(err := self.rotate_nozzle(nozzle, Angle.from_degrees(0))):
            return err

        if is_err(err := self.move_nozzle(nozzle, location, safe_z=True)):
            return err

        if is_err(err := self.pneumatics.enable_vacuum(nozzle)):
            return err

        # TODO: Should this lift the nozzle?

        self.state.nozzle_has_part[nozzle] = True

        return Ok()

    def place(self, nozzle: int, location: Vec3D, rotation: Angle):
        if is_err(err := self._check_nozzle_index(nozzle)):
            return err

        if not self.state.nozzle_has_part[nozzle]:
            return Err(InvalidStateError(f"Nozzle {nozzle} does not have a part"))

        if is_err(err := self.rotate_nozzle(nozzle, rotation)):
            return err

        if is_err(err := self.move_nozzle(nozzle, location, safe_z=True)):
            return err

        if is_err(err := self.pneumatics.disable_vacuum(nozzle)):
            return err

        # TODO: Should this lift the nozzle?

        self.state.nozzle_has_part[nozzle] = False

        return Ok()

    def discard(self, nozzle: int):
        if is_err(err := self._check_nozzle_index(nozzle)):
            return err

        location = self.config.discard_location

        if is_err(err := self.move_nozzle(nozzle, location, safe_z=True)):
            return err

        if is_err(err := self.pneumatics.disable_vacuum(nozzle)):
            return err

        self.state.nozzle_has_part[nozzle] = False

        return Ok()


class PickAndPlaceError(Exception):
    pass


class InvalidStateError(PickAndPlaceError):
    pass


class InvalidActionError(PickAndPlaceError):
    pass
