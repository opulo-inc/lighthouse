# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


"""Adapters for connecting `PickAndPlace` to `pnp.calibration`'s `IRobot` types, simplifying the large `PickAndPlace` interface for them."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, override

from glimmer.common.geometry import Vec2, Vec3
from glimmer.pnp.part_alignment import PartAligner
from glimmer.vision.image import VisionImage

from .calibration.backlash_measurement import BacklashMeasurer
from .calibration.bottom_camera_calibration import BottomCameraCalibrator, CameraCalibration
from .calibration.nozzle_mark_offset_calibration import NozzleMarkOffsetCalibrator
from .calibration.nozzle_offset_calibration import NozzleOffsetCalibrator

if TYPE_CHECKING:
    from .pnp import PickAndPlace


@dataclass(kw_only=True, frozen=True, slots=True)
class BasicRobot:
    """Common `IRobot` methods used by most calibrators."""

    pnp: PickAndPlace

    def is_homed(self) -> bool:
        return self.pnp.is_homed()

    def is_xy_calibrated(self) -> bool:
        return self.pnp.is_xy_calibrated()

    def head_position(self) -> Vec2:
        return self.pnp.head_position()

    def move_camera(self, x: float, y: float) -> None:
        self.pnp.move_xy(x=x, y=y, safe_z=True)

    def homing_fiducial_position(self) -> Vec2:
        return self.pnp.settings.homing_fiducial_position


@dataclass(kw_only=True, frozen=True, slots=True)
class NozzleRobot(BasicRobot):
    """An `IRobot` that moves a nozzle around."""

    nozzle: str

    def nozzle_offset(self) -> Vec2:
        return self.pnp.settings.nozzles[self.nozzle].offset

    def move(self, x: float, y: float) -> None:
        self.pnp.move_nozzle_xy(nozzle=self.nozzle, x=x, y=y, safe_z=True)

    def move_relative(self, x: float, y: float) -> None:
        self.pnp.move_nozzle_xy_relative(nozzle=self.nozzle, x=x, y=y, safe_z=True)

    def move_z(self, z: float) -> None:
        self.pnp.move_nozzle_z(nozzle=self.nozzle, z=z)

    def rotate(self, a: float) -> None:
        self.pnp.rotate_nozzle(nozzle=self.nozzle, rotation=a)

    def move_safe_z(self) -> None:
        self.pnp.move_safe_z()

    def move_nozzle_to_homing_fiducial(self) -> None:
        self.pnp.move_nozzle_xy(self.nozzle, *self.pnp.settings.homing_fiducial_position, safe_z=True)
        self.pnp.move_nozzle_z(self.nozzle, self.pnp.settings.workplane_z + 1)

    def save_nozzle_offset(self, offset: Vec2) -> None:
        self.pnp.save_nozzle_xy_offset(self.nozzle, offset)


@dataclass(kw_only=True, frozen=True, slots=True)
class PartAlignRobot(PartAligner.IRobot):
    pnp: PickAndPlace
    nozzle: str
    z_offset: float = 0

    @property
    def _origin(self) -> Vec2:
        return self.pnp.bottom_camera_position()

    @property
    def _focal_z(self) -> float:
        return self.pnp.settings.bottom_camera.focal_plane_z

    @property
    def _z(self) -> float:
        return self._focal_z + self.z_offset

    @override
    def position(self):
        return self.pnp.nozzle_position(self.nozzle).xy - self._origin

    @override
    def move(self, xy):
        xy = self._origin + xy
        self.pnp.move_nozzle_xy(self.nozzle, *xy)
        self.pnp.move_nozzle_z(self.nozzle, self._z)

    @override
    def rotation(self):
        return self.pnp.nozzle_rotation(self.nozzle)

    @override
    def rotate(self, angle):
        self.pnp.rotate_nozzle(self.nozzle, angle)

    @override
    def capture_image(self):
        return self.pnp.capture_image("bottom")


@dataclass(kw_only=True, frozen=True, slots=True)
class BottomCameraCalibrationRobot(NozzleRobot, BottomCameraCalibrator.IRobot):
    z: float | None = None

    @override
    def camera_position(self) -> Vec2:
        return self.pnp.settings.bottom_camera.position

    @override
    def move(self, x: float, y: float) -> None:
        self.pnp.move_nozzle_xy(nozzle=self.nozzle, x=x, y=y, safe_z=True)
        if self.z is not None:
            self.pnp.move_nozzle_z(nozzle=self.nozzle, z=self.z)

    @override
    def capture_image(self) -> VisionImage:
        return self.pnp.capture_image("bottom")

    @override
    def save_camera_calibration(self, calibration: CameraCalibration) -> None:
        # TODO: This currently directly modifies the settings, which do *not* get saved automatically. We should
        # eventually make this persist the settings.
        current = self.pnp.settings.bottom_camera

        current.matrix = calibration.matrix
        current.image_size = calibration.image_size
        current.position = calibration.position
        current.pixels_per_mm = calibration.pixels_per_mm
        current.flip_y = calibration.flip_y


@dataclass(kw_only=True, frozen=True, slots=True)
class NozzleOffsetCalibrationRobot(NozzleRobot, NozzleOffsetCalibrator.IRobot):
    z: float | None = None

    _initial_nozzle_offset: Vec2 = field(init=False)

    def __post_init__(self):
        object.__setattr__(
            self,
            "_initial_nozzle_offset",
            self.pnp.settings.nozzles[self.nozzle].offset,
        )

    @override
    def initial_nozzle_offset(self) -> Vec2:
        return self._initial_nozzle_offset

    @override
    def camera_position(self) -> Vec2:
        return self.pnp.settings.bottom_camera.position

    @override
    def move(self, x: float, y: float) -> None:
        # NOTE: This expects to move the *head*, not the nozzle.
        self.pnp.move_xy(x=x, y=y, safe_z=True)
        if self.z is not None:
            self.pnp.move_nozzle_z(nozzle=self.nozzle, z=self.z)

    @override
    def capture_image(self) -> VisionImage:
        return self.pnp.capture_image("bottom")


@dataclass(kw_only=True, frozen=True, slots=True)
class NozzleMarkOffsetCalibrationRobot(NozzleRobot, NozzleMarkOffsetCalibrator.IRobot):
    @override
    def default_nozzle_mark_position(self) -> Vec3:
        return Vec3(self.pnp.settings.homing_fiducial_position, self.pnp.settings.workplane_z)

    @override
    def capture_image(self) -> VisionImage:
        return self.pnp.capture_image("bottom")


@dataclass(kw_only=True, frozen=True, slots=True)
class BacklashMeasurerRobot(NozzleRobot, BacklashMeasurer.IRobot):
    @override
    def disable_backlash_compensation(self) -> None:
        self.pnp.motion.set_backlash_compensation(False)  # type: ignore

    @override
    def capture_image(self, *, settle_time: float) -> VisionImage:
        return self.pnp.capture_image("top", settle_time=settle_time)
