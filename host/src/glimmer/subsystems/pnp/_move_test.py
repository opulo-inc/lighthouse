# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from decimal import Decimal

from glimmer.common.math import BBox3D, Vec2D, Vec3D

from ._move import (
    ActionMoveTo,
    MotionParams,
    MoveError,
    apply_destination_axis_limits,
    apply_destination_xy_calibration,
    generate_move,
)


def test_apply_destination_xy_calibration():
    nominal_ref = Vec2D(100, 100)
    measured_ref = Vec2D(101, 99)

    # Passing in the ref position should return the measured ref location
    result = apply_destination_xy_calibration(
        Vec3D(100, 100, 50),
        ref_location=nominal_ref,
        measured_location=measured_ref,
    )
    assert result == Vec3D(101, 99, 50)


def test_apply_destination_axis_limits():
    limits = BBox3D(Vec3D(0, 0, 0), Vec3D(100, 100, 100))

    # Passing a dest inside the limits should return them unmodified
    result = apply_destination_axis_limits(
        Vec3D(50, 50, 50),
        axes_limits=limits,
    )
    assert result == Vec3D(50, 50, 50)

    # Passing a dest outside of the limits should clip into the coordinate space.
    result = apply_destination_axis_limits(
        Vec3D(-1, -1, -1),
        axes_limits=limits,
    )
    assert result == Vec3D(0, 0, 0)


def test_generate_move_no_cal_no_safe_z():
    params = MotionParams()
    params.state.is_homed = True

    actions = list(generate_move(Vec3D(50, 50, 10), motion_params=params, apply_calibration=False, safe_z=False))

    assert len(actions) == 1
    assert actions[0] == ActionMoveTo(
        dict(x=Decimal(50), y=Decimal(50), z=Decimal(10)),
        velocity=params.config.velocity,
        acceleration=params.config.acceleration,
    )


def test_generate_move_defaults():
    params = MotionParams()
    params.state.is_homed = True
    params.state.measured_homing_fiducial_location = Vec2D(49, 51)

    actions = list(generate_move(Vec3D(50, 50, 10), motion_params=params))

    assert len(actions) == 3
    # First move to safe Z
    assert actions[0] == ActionMoveTo(
        dict(z=params.config.safe_z),
        velocity=params.config.velocity,
        acceleration=params.config.acceleration,
    )
    # Then move the XY gantry to the *adjusted* position
    assert actions[1] == ActionMoveTo(
        dict(x=Decimal(49), y=Decimal(51)),
        velocity=params.config.velocity,
        acceleration=params.config.acceleration,
    )
    # Then move Z down
    assert actions[2] == ActionMoveTo(
        dict(z=Decimal(10)),
        velocity=params.config.velocity,
        acceleration=params.config.acceleration,
    )


def test_generate_move_no_cal():
    params = MotionParams()
    params.state.is_homed = True
    params.state.measured_homing_fiducial_location = Vec2D(49, 51)

    actions = list(generate_move(Vec3D(50, 50, 10), motion_params=params, apply_calibration=False))

    assert len(actions) == 3
    # First move to safe Z
    assert actions[0] == ActionMoveTo(
        dict(z=params.config.safe_z),
        velocity=params.config.velocity,
        acceleration=params.config.acceleration,
    )
    # Then move the XY gantry
    assert actions[1] == ActionMoveTo(
        dict(x=Decimal(50), y=Decimal(50)),
        velocity=params.config.velocity,
        acceleration=params.config.acceleration,
    )
    # Then move Z down
    assert actions[2] == ActionMoveTo(
        dict(z=Decimal(10)),
        velocity=params.config.velocity,
        acceleration=params.config.acceleration,
    )


def test_generate_move_home_error():
    params = MotionParams()
    params.state.is_homed = False

    actions = list(generate_move(Vec3D(50, 50, 10), motion_params=params, apply_calibration=True))

    assert len(actions) == 1
    assert isinstance(actions[0], MoveError)


def test_generate_move_cal_error():
    params = MotionParams()
    params.state.is_homed = True
    params.state.measured_homing_fiducial_location = None

    actions = list(generate_move(Vec3D(50, 50, 10), motion_params=params, apply_calibration=True))

    assert len(actions) == 1
    assert isinstance(actions[0], MoveError)
