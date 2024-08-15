# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from decimal import Decimal
from typing import Any, Literal, Protocol, override

import pydantic

from glimmer.common.math import Angle, BBox3D, Vec2D, Vec3D
from glimmer.common.result import Err, Ok, Result, is_err


class MoverConfig(pydantic.BaseModel):
    axes_limits: BBox3D = BBox3D(Vec3D(0, 0, 0), Vec3D(100, 100, 100))
    safe_z: Decimal = Decimal(50)

    velocity: Decimal = Decimal(100)
    acceleration: Decimal = Decimal(1000)

    park_location: Vec2D = Vec2D(0, 0)


class MoverState(pydantic.BaseModel):
    is_homed: bool = False
    xy_offset: Vec2D | None = None

    def check_homed(self) -> Result[Literal[True], MoveError]:
        if self.is_homed:
            return Ok(value=True)
        return Err(MoveError("Machine has not been homed"))

    def check_xy_offset(self) -> Result[Vec2D, MoveError]:
        if self.xy_offset is not None:
            return Ok(self.xy_offset)
        return Err(MoveError("X/Y offset not measured"))


class IMoverActions(Protocol):
    def apply_velocity_and_acceleration(self, velocity: Decimal, acceleration: Decimal) -> None: ...
    def move_to_safe_z(self, safe_z: Decimal) -> None: ...
    def move_to_xy(self, x: Decimal, y: Decimal) -> None: ...
    def move_to_z(self, z: Decimal) -> None: ...
    def move_to_xyz(self, x: Decimal, y: Decimal, z: Decimal) -> None: ...
    def rotate_to_a(self, angle: Angle) -> None: ...
    def rotate_to_b(self, angle: Angle) -> None: ...
    def home_xy(self) -> None: ...
    def home_z(self) -> None: ...


class MoveError(Exception):
    pass


type MoveResult[T] = Result[T, MoveError]


class IMover(Protocol):
    config: MoverConfig
    state: MoverState

    def perform_move(self, *, destination: Vec3D | Vec2D, safe_z: bool = True) -> MoveResult[Vec3D]: ...
    def perform_uncalibrated_move(self, *, destination: Vec3D | Vec2D, safe_z: bool = True) -> MoveResult[Vec3D]: ...
    def perform_home(self) -> MoveResult[None]: ...
    def perform_home_if_needed(self) -> MoveResult[bool]: ...
    def perform_rotation(self, a: Angle | None = None, b: Angle | None = None) -> MoveResult[None]: ...


class MoverStub(IMover):
    def __init__(self):
        super().__init__()
        self.config = MoverConfig()
        self.state = MoverState()
        self.calls = []
        self.perform_move_result: Callable[..., MoveResult[Any]] = lambda x: Ok(x)
        self.perform_home_result: Callable[..., MoveResult[Any]] = lambda x: Ok(x)
        self.perform_rotation_result: Callable[..., MoveResult[Any]] = lambda a, b: Ok()

    @override
    def perform_move(self, *, destination: Vec3D | Vec2D, safe_z: bool = True):
        self.calls.append(("perform_move", destination, safe_z))
        return self.perform_move_result(destination)

    @override
    def perform_uncalibrated_move(self, *, destination: Vec3D | Vec2D, safe_z: bool = True):
        self.calls.append(("perform_uncalibrated_move", destination, safe_z))
        return self.perform_move_result(destination)

    @override
    def perform_home(self):
        self.calls.append(("perform_home",))
        return self.perform_home_result(None)

    @override
    def perform_home_if_needed(self):
        self.calls.append(("perform_home_if_needed",))
        return self.perform_home_result(True)  # noqa: FBT003

    @override
    def perform_rotation(self, a: Angle | None = None, b: Angle | None = None) -> MoveResult[None]:
        self.calls.append(("perform_rotation", a, b))
        return self.perform_rotation_result(a, b)


class Mover(IMover):
    actions: IMoverActions
    config: MoverConfig
    state: MoverState

    def __init__(self, actions: IMoverActions, config: MoverConfig | None = None):
        super().__init__()
        self.actions = actions
        self.config = config if config is not None else MoverConfig()
        self.state = MoverState()

    @override
    def perform_move(
        self,
        *,
        destination: Vec3D | Vec2D,
        safe_z: bool = True,
    ):
        """
        Carries out the requested move accounting for X/Y calibration and safe Z.
        """
        config = self.config
        state = self.state

        if is_err(offset := state.check_xy_offset()):
            return offset

        destination = destination + offset.unwrap()

        # TODO: Should this preserve the current Z?
        destination = as_vec3d(destination, config.safe_z)

        return self.perform_uncalibrated_move(destination=destination, safe_z=safe_z)

    @override
    def perform_uncalibrated_move(self, *, destination: Vec3D | Vec2D, safe_z: bool = True):
        """
        Like `perform_move()`, but doesn't require or apply xy calibration.
        """
        actions = self.actions
        config = self.config
        state = self.state

        if is_err(err := state.check_homed()):
            return err

        velocity = config.velocity
        acceleration = config.acceleration
        actions.apply_velocity_and_acceleration(velocity, acceleration)

        # TODO: Should this preserve the current Z?
        destination = as_vec3d(destination, config.safe_z)

        destination = apply_destination_axis_limits(destination, axes_limits=config.axes_limits)

        if safe_z:
            actions.move_to_safe_z(config.safe_z)
            actions.move_to_xy(destination.x, destination.y)
            actions.move_to_z(destination.z)
        else:
            actions.move_to_xyz(destination.x, destination.y, destination.z)

        result = destination

        return Ok(result)

    @override
    def perform_rotation(self, a: Angle | None = None, b: Angle | None = None) -> MoveResult[None]:
        if a is not None:
            self.actions.rotate_to_a(a)
        if b is not None:
            self.actions.rotate_to_b(b)

        return Ok()

    @override
    def perform_home(self):
        actions = self.actions

        # TODO: It's possible to damage the machine if attempting to home without the user manually putting the heads in the
        # safe Z zone. Figure out how to handle this.

        # TODO: Handle homing errors
        actions.home_xy()
        actions.home_z()
        actions.move_to_safe_z(self.config.safe_z)

        self.state.is_homed = True

        return Ok()

    @override
    def perform_home_if_needed(self):
        if self.state.is_homed:
            return Ok(value=False)

        if is_err(err := self.perform_home()):
            return err

        return Ok(value=True)


def apply_destination_axis_limits(destination: Vec3D, *, axes_limits: BBox3D) -> Vec3D:
    return axes_limits.constrain_point(destination)


def as_vec3d(value: Vec2D | Vec3D, z: Decimal):
    if isinstance(value, Vec3D):
        return value
    return Vec3D(value.x, value.y, z)
