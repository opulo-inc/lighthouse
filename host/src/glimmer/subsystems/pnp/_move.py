# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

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
):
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

    if safe_z:
        yield from generate_move_to_safe_z(motion_params.config)

        yield ActionMoveTo(
            axes=dict(x=destination.x, y=destination.y),
            velocity=velocity,
            acceleration=acceleration,
        )

        yield ActionMoveTo(
            axes=dict(z=destination.z),
            velocity=velocity,
            acceleration=acceleration,
        )

    else:
        yield ActionMoveTo(
            axes=dict(x=destination.x, y=destination.y, z=destination.z),
            velocity=velocity,
            acceleration=acceleration,
        )


def generate_move_to_safe_z(config: MotionConfig):
    yield ActionMoveTo(
        axes=dict(z=config.safe_z),
        velocity=config.velocity,
        acceleration=config.acceleration,
    )


@dataclass()
class ActionMoveTo:
    axes: dict[str, Decimal]
    velocity: Decimal
    acceleration: Decimal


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
