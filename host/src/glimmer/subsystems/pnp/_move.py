# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from decimal import Decimal
from typing import Literal, Protocol

import pydantic

from glimmer.common.math import BBox3D, Vec2D, Vec3D
from glimmer.common.result import Err, Ok, Result, is_err


class MotionConfig(pydantic.BaseModel):
    axes_limits: BBox3D = BBox3D(Vec3D(0, 0, 0), Vec3D(100, 100, 100))
    safe_z: Decimal = Decimal(50)

    velocity: Decimal = Decimal(100)
    acceleration: Decimal = Decimal(1000)

    park_location: Vec2D = Vec2D(0, 0)
    homing_fiducial_location: Vec2D = Vec2D(50, 50)


class MotionState(pydantic.BaseModel):
    is_homed: bool = False
    measured_homing_fiducial_location: Vec2D | None = None

    def check_homed(self) -> Result[Literal[True], MoveError]:
        if self.is_homed:
            return Ok(value=True)
        return Err(MoveError("Machine has not been homed"))

    def check_measured_homing_fiducial(self) -> Result[Vec2D, MoveError]:
        if self.measured_homing_fiducial_location is not None:
            return Ok(self.measured_homing_fiducial_location)
        return Err(MoveError("Homing fiducial not yet measured"))


class MotionParams(pydantic.BaseModel):
    config: MotionConfig = MotionConfig()
    state: MotionState = MotionState()


class IMoveActions(Protocol):
    def apply_velocity_and_acceleration(self, velocity: Decimal, acceleration: Decimal) -> None: ...
    def move_to_safe_z(self, safe_z: Decimal) -> None: ...
    def move_to(self, **axes: Decimal) -> None: ...


def perform_move(
    actions: IMoveActions,
    params: MotionParams,
    *,
    destination: Vec3D,
    apply_calibration: bool = True,
    safe_z: bool = True,
) -> Result[Literal[True], MoveError]:
    """
    Carries out the requested move accounting for X/Y calibration and safe Z.
    """

    if not (err := params.state.check_homed()):
        return err

    if apply_calibration:
        if is_err(location_or_err := params.state.check_measured_homing_fiducial()):
            return location_or_err

        result = apply_destination_xy_calibration(
            destination,
            ref_location=params.config.homing_fiducial_location,
            measured_location=location_or_err.unwrap(),
        )
        destination = result

    destination = apply_destination_axis_limits(destination, axes_limits=params.config.axes_limits)

    velocity = params.config.velocity
    acceleration = params.config.acceleration
    actions.apply_velocity_and_acceleration(velocity, acceleration)

    if safe_z:
        actions.move_to_safe_z(params.config.safe_z)
        actions.move_to(x=destination.x, y=destination.y)
        actions.move_to(z=destination.z)
    else:
        actions.move_to(x=destination.x, y=destination.y, z=destination.z)

    return Ok(value=True)


class MoveError(Exception):
    pass


def apply_destination_xy_calibration(
    destination: Vec3D,
    *,
    ref_location: Vec2D,
    measured_location: Vec2D,
) -> Vec3D:
    offset = measured_location - ref_location
    adjusted = destination + offset
    return adjusted


def apply_destination_axis_limits(destination: Vec3D, *, axes_limits: BBox3D):
    return axes_limits.constrain_point(destination)
