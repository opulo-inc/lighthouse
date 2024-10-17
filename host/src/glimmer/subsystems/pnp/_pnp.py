# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import time
from decimal import Decimal
from typing import Literal, Protocol

import pydantic

from glimmer.common import logging
from glimmer.common.math import Vec2D, Vec3D
from glimmer.common.math.angle import Angle
from glimmer.common.math.bbox3d import BBox3D
from glimmer.common.result import Err, Ok, Result, is_err
from glimmer.subsystems import vision
from glimmer.subsystems.vision.fiducial_detection import (
    FiducialMeasurement,
    ImageAnnotations,
    annotate_fiducials,
    detect_fiducials,
)

# TODO: Move exception, config, and state classes to types.py


class PickAndPlaceError(Exception):
    pass


class InvalidStateError(PickAndPlaceError):
    pass


class InvalidActionError(PickAndPlaceError):
    pass


class PickAndPlaceConfig(pydantic.BaseModel):
    axes_limits: BBox3D = BBox3D(Vec3D(0, 0, 0), Vec3D(433, 487, 63))
    safe_z: Decimal = Decimal(31.5)
    velocity_mm_s: Decimal = Decimal(150)
    acceleration_mm_s2: Decimal = Decimal(3000)
    park_location: Vec2D = Vec2D(0, 0)
    homing_fiducial_location: Vec2D = Vec2D("218.198", "187.419")
    discard_location: Vec3D = Vec3D(0, 0, 0)
    top_camera_ppmm: float = 76.80001966080503
    nozzle_offsets: list[Vec2D] = pydantic.Field(
        default_factory=lambda: [Vec2D("-22.811", "-73.162"), Vec2D("22.811", "-73.162")]
    )


class PickAndPlaceState(pydantic.BaseModel):
    is_connected: bool = False
    is_homed: bool = False
    xy_offset: Vec2D | None = None
    location: Vec3D = Vec3D(0, 0, 0)
    nozzle_has_part: list[bool] = pydantic.Field(default_factory=lambda: [False, False])

    def check_connected(self) -> Result[Literal[True], InvalidStateError]:
        if self.is_connected:
            return Ok(value=True)
        return Err(InvalidStateError("Machine not connected"))

    def check_homed(self) -> Result[Literal[True], InvalidStateError]:
        if self.is_homed:
            return Ok(value=True)
        return Err(InvalidStateError("Machine has not been homed"))

    def check_xy_calibrated(self) -> Result[Vec2D, InvalidStateError]:
        if self.xy_offset is not None:
            return Ok(self.xy_offset)
        return Err(InvalidStateError("X/Y offset not measured"))


class IPickAndPlaceActions(Protocol):
    # TODO: All of these should return Result/Err/Ok

    def apply_velocity_and_acceleration(self, velocity: Decimal, acceleration: Decimal) -> None: ...
    def move_to_safe_z(self, safe_z: Decimal) -> None: ...
    def move_to_xy(self, x: Decimal, y: Decimal) -> None: ...
    def move_to_z(self, z: Decimal) -> None: ...
    def move_to_xyz(self, x: Decimal, y: Decimal, z: Decimal) -> None: ...
    def rotate_nozzle(self, nozzle: int, angle: Angle) -> None: ...
    def home_xy(self) -> None: ...
    def home_z(self) -> None: ...
    def finish_moves(self) -> None: ...
    def enable_vacuum(self, nozzle: int) -> None: ...
    def disable_vacuum(self, nozzle: int) -> None: ...
    def get_top_camera_snapshot(self) -> bytes: ...


class PickAndPlace:
    config: PickAndPlaceConfig
    state: PickAndPlaceState
    actions: IPickAndPlaceActions

    def __init__(self, *, actions: IPickAndPlaceActions):
        super().__init__()
        self.config = PickAndPlaceConfig()
        self.state = PickAndPlaceState()
        self.actions = actions

    def handle_machine_connected(self):
        self.state.is_connected = True

    def handle_machine_disconnected(self):
        self.state.is_connected = False
        self.state.is_homed = False
        self.state.xy_offset = None

    def uncalibrated_move(self, *, destination: Vec3D | Vec2D, safe_z: bool = True):
        actions = self.actions
        config = self.config
        state = self.state

        if is_err(err := state.check_homed()):
            return err

        actions.apply_velocity_and_acceleration(config.velocity_mm_s, config.acceleration_mm_s2)

        # TODO: This should preserve the current Z if not using safe_z
        destination = _as_vec3d(destination, config.safe_z)

        destination = config.axes_limits.constrain_point(destination)

        if safe_z:
            actions.move_to_safe_z(config.safe_z)
            actions.move_to_xy(destination.x, destination.y)
            actions.move_to_z(destination.z)
        else:
            actions.move_to_xyz(destination.x, destination.y, destination.z)

        actions.finish_moves()

        result = destination

        return Ok(result)

    def move(self, destination: Vec2D | Vec3D, *, safe_z: bool = True) -> Result[Vec3D, PickAndPlaceError]:
        result = self.state.check_xy_calibrated()
        if is_err(result):
            return result

        offset = result.unwrap()
        destination = destination + offset

        result = self.uncalibrated_move(destination=destination, safe_z=safe_z)
        return result

    def move_camera(self, destination: Vec2D, *, safe_z: bool = True) -> Result[Vec2D, PickAndPlaceError]:
        dest = Vec3D(destination.x, destination.y, self.config.safe_z)

        result = self.move(dest, safe_z=safe_z)
        if is_err(result):
            return result

        return Ok(result.unwrap().xy)

    def _check_nozzle_index(self, nozzle: int) -> Result[None, InvalidActionError]:
        if nozzle > len(self.config.nozzle_offsets):
            return Err(InvalidActionError(f"nozzle must be less than {len(self.config.nozzle_offsets)}, got {nozzle}"))
        return Ok()

    def move_nozzle(self, nozzle: int, destination: Vec3D, *, safe_z: bool = True) -> Result[Vec3D, PickAndPlaceError]:
        if is_err(err := self._check_nozzle_index(nozzle)):
            return err

        dest = destination - self.config.nozzle_offsets[nozzle]

        return self.move(dest, safe_z=safe_z)

    def rotate_nozzle(self, nozzle: int, angle: Angle) -> Result[Angle, PickAndPlaceError]:
        if is_err(err := self.state.check_connected()):
            return err
        if is_err(err := self._check_nozzle_index(nozzle)):
            return err

        self.actions.rotate_nozzle(nozzle, angle)

        return Ok(angle)

    def home(self) -> Result[None, PickAndPlaceError]:
        if is_err(err := self.state.check_connected()):
            return err

        actions = self.actions

        # TODO: It's possible to damage the machine if attempting to home without the user manually putting the heads in the
        # safe Z zone. Figure out how to handle this.

        # TODO: Handle homing errors
        actions.home_xy()
        actions.home_z()
        actions.move_to_safe_z(self.config.safe_z)

        self.state.is_homed = True
        self.state.xy_offset = None

        return Ok()

    def calibrate_xy(self) -> Result[Vec2D, PickAndPlaceError]:
        if is_err(err := self.state.check_connected()):
            return err

        if not self.state.is_homed and is_err(err := self.home()):
            return err

        offset = self.state.xy_offset = None
        ppmm = self.config.top_camera_ppmm
        measurement_position = self.config.homing_fiducial_location

        for _ in range(3):
            err = self.uncalibrated_move(destination=measurement_position, safe_z=True)
            if is_err(err):
                return err

            # TODO: This waits for the camera to settle, maybe this should be moved elsewhere?
            time.sleep(0.2)

            # TODO: Handle snapshot error
            snapshot = self.actions.get_top_camera_snapshot()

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
            logging.success("measured homing fiducial", offset=offset)

            measurement_position += offset

        if offset is None:
            return Err(PickAndPlaceError("couldn't calibrate home, fiducial not found"))

        self.state.xy_offset = offset

        return Ok(offset)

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

    def enable_vacuum(self, nozzle: int) -> Result[None, PickAndPlaceError]:
        if is_err(err := self._check_nozzle_index(nozzle)):
            return err

        self.actions.enable_vacuum(nozzle)
        return Ok()

    def disable_vacuum(self, nozzle: int) -> Result[None, PickAndPlaceError]:
        if is_err(err := self._check_nozzle_index(nozzle)):
            return err

        self.actions.disable_vacuum(nozzle)
        return Ok()

    def pick(self, nozzle: int, location: Vec3D):
        if is_err(err := self._check_nozzle_index(nozzle)):
            return err

        if self.state.nozzle_has_part[nozzle]:
            return Err(InvalidStateError(f"Nozzle {nozzle} already has a part"))

        if is_err(err := self.rotate_nozzle(nozzle, Angle.from_degrees(0))):
            return err

        if is_err(err := self.move_nozzle(nozzle, location, safe_z=True)):
            return err

        if is_err(err := self.enable_vacuum(nozzle)):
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

        if is_err(err := self.disable_vacuum(nozzle)):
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

        if is_err(err := self.disable_vacuum(nozzle)):
            return err

        self.state.nozzle_has_part[nozzle] = False

        return Ok()


def _as_vec3d(value: Vec2D | Vec3D, z: Decimal):
    if isinstance(value, Vec3D):
        return value
    return Vec3D(value.x, value.y, z)
