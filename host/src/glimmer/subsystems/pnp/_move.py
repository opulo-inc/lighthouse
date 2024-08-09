# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from dataclasses import dataclass
from decimal import Decimal

import pydantic

from glimmer.common.math import BBox3D, Vec2D, Vec3D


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


class MotionParams(pydantic.BaseModel):
    config: MotionConfig = MotionConfig()
    state: MotionState = MotionState()


def generate_move(
    destination: Vec3D,
    *,
    motion_params: MotionParams,
    apply_calibration: bool = True,
    safe_z: bool = True,
) -> Generator[Actions | MoveError, None, None]:
    """
    Generates a list of actions to perform to carry out the requested move, accounting for calibration and safe Z.
    """

    if not motion_params.state.is_homed:
        yield MoveError("Machine has not been homed")
        return

    if apply_calibration:
        result = apply_destination_xy_calibration(
            destination,
            ref_location=motion_params.config.homing_fiducial_location,
            measured_location=motion_params.state.measured_homing_fiducial_location,
        )

        if isinstance(result, MoveError):
            yield result
            return

        destination = result

    destination = apply_destination_axis_limits(destination, axes_limits=motion_params.config.axes_limits)

    velocity = motion_params.config.velocity
    acceleration = motion_params.config.acceleration
    yield ApplyVelocityAndAcceleration(velocity, acceleration)

    if safe_z:
        yield MoveToSafeZ(motion_params.config.safe_z)

        yield MoveTo(
            axes=dict(x=destination.x, y=destination.y),
        )

        yield MoveTo(
            axes=dict(z=destination.z),
        )

    else:
        yield MoveTo(
            axes=dict(x=destination.x, y=destination.y, z=destination.z),
        )


def generate_move_to_safe_z(*, motion_params: MotionParams):
    if not motion_params.state.is_homed:
        yield MoveError("Machine has not been homed")
        return

    yield MoveToSafeZ(motion_params.config.safe_z)


@dataclass
class ApplyVelocityAndAcceleration:
    velocity: Decimal
    acceleration: Decimal


@dataclass
class MoveToSafeZ:
    safe_z: Decimal


@dataclass()
class MoveTo:
    axes: dict[str, Decimal]


type Actions = ApplyVelocityAndAcceleration | MoveToSafeZ | MoveTo


class MoveError(Exception):
    pass


def apply_destination_xy_calibration(
    destination: Vec3D,
    *,
    ref_location: Vec2D,
    measured_location: Vec2D | None,
) -> Vec3D | MoveError:
    if measured_location is None:
        msg = "Homing fiducial not yet measured"
        return MoveError(msg)

    offset = measured_location - ref_location
    adjusted = destination + offset
    return adjusted


def apply_destination_axis_limits(destination: Vec3D, *, axes_limits: BBox3D):
    return axes_limits.constrain_point(destination)
