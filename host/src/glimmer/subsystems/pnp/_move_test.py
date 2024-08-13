# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from decimal import Decimal
from typing import override

import pytest

from glimmer.common.math import BBox3D, Vec2D, Vec3D
from glimmer.common.result import is_err, is_ok

from ._move import (
    IMoverActions,
    MoveError,
    Mover,
    apply_destination_axis_limits,
    apply_destination_xy_calibration,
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


class MoverActionsStub(IMoverActions):
    def __init__(self):
        super().__init__()
        self.moves = []
        self.velocity = None
        self.acceleration = None

    @override
    def apply_velocity_and_acceleration(self, velocity: Decimal, acceleration: Decimal) -> None:
        self.velocity = velocity
        self.acceleration = acceleration

    @override
    def move_to_safe_z(self, safe_z: Decimal) -> None:
        self.moves.append(("move_to_safe_z", safe_z))

    @override
    def move_to_xy(self, x: Decimal, y: Decimal) -> None:
        self.moves.append(("move_to_xy", x, y))

    @override
    def move_to_z(self, z: Decimal) -> None:
        self.moves.append(("move_to_z", z))

    @override
    def move_to_xyz(self, x: Decimal, y: Decimal, z: Decimal) -> None:
        self.moves.append(("move_to_xyz", x, y, z))

    @override
    def home_xy(self) -> None:
        self.moves.append("home_xy")

    @override
    def home_z(self) -> None:
        self.moves.append("home_z")


def test_perform_uncalibrated_move_no_safe_z():
    actions = MoverActionsStub()
    mover = Mover(actions)
    mover.state.is_homed = True

    result = mover.perform_uncalibrated_move(destination=Vec3D(50, 50, 10), safe_z=False)

    assert is_ok(result)

    assert actions.velocity == mover.config.velocity
    assert actions.acceleration == mover.config.acceleration

    assert len(actions.moves) == 1
    assert actions.moves[0] == (
        "move_to_xyz",
        Decimal(50),
        Decimal(50),
        Decimal(10),
    )


def test_perform_uncalibrated_move():
    actions = MoverActionsStub()
    mover = Mover(actions)
    mover.state.is_homed = True
    mover.state.measured_homing_fiducial_location = Vec2D(49, 51)

    result = mover.perform_uncalibrated_move(destination=Vec3D(50, 50, 10))

    assert is_ok(result)

    assert len(actions.moves) == 3

    # First move to safe Z
    assert actions.moves[0] == ("move_to_safe_z", mover.config.safe_z)

    # Then move the XY gantry to the specified position **without** adjusting for calibration
    assert actions.moves[1] == (
        "move_to_xy",
        Decimal(50),
        Decimal(50),
    )

    # Finally, move Z down
    assert actions.moves[2] == (
        "move_to_z",
        Decimal(10),
    )


def test_perform_move():
    actions = MoverActionsStub()
    mover = Mover(actions)
    mover.state.is_homed = True
    mover.state.measured_homing_fiducial_location = Vec2D(49, 51)

    result = mover.perform_move(destination=Vec3D(50, 50, 10))

    assert is_ok(result)

    assert actions.velocity == mover.config.velocity
    assert actions.acceleration == mover.config.acceleration

    assert len(actions.moves) == 3

    # First move to safe Z
    assert actions.moves[0] == ("move_to_safe_z", mover.config.safe_z)

    # Then move the XY gantry to the *adjusted* position
    assert actions.moves[1] == (
        "move_to_xy",
        Decimal(49),
        Decimal(51),
    )

    # Finally, move Z down
    assert actions.moves[2] == (
        "move_to_z",
        Decimal(10),
    )


def test_perform_move_not_homed():
    actions = MoverActionsStub()
    mover = Mover(actions)
    mover.state.is_homed = False
    mover.state.measured_homing_fiducial_location = Vec2D(1, 1)

    result = mover.perform_move(destination=Vec3D(50, 50, 10))

    assert is_err(result)

    with pytest.raises(MoveError, match="home"):
        result.unwrap()


def test_form_move_not_calibrated():
    actions = MoverActionsStub()
    mover = Mover(actions)
    mover.state.is_homed = True
    mover.state.measured_homing_fiducial_location = None

    result = mover.perform_move(destination=Vec3D(50, 50, 10))

    assert is_err(result)

    with pytest.raises(MoveError, match="fiducial"):
        result.unwrap()
