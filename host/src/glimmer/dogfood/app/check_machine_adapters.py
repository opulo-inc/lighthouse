# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.common.geometry import Vec3
from glimmer.common.result import Err, Ok
from glimmer.dogfood.app.checks import (
    measurement,
)
from glimmer.dogfood.app.flows import (
    bottom_camera,
    mechanical_home,
    primary_nozzle,
    secondary_nozzle,
    setup_photon_feeder,
    setup_strip_feeder,
    visual_home,
)
from glimmer.pnp import PickAndPlace
from glimmer.pnp._pnp_robots import BottomCameraCalibrationRobot
from glimmer.pnp.calibration.bottom_camera_calibration import BottomCameraCalibrator
from glimmer.pnp.errors import DetectionError, PickAndPlaceError
from glimmer.pnp.vision.nozzle_detection import NozzleDetector


@dataclass(kw_only=True, slots=True, frozen=True)
class MechanicalHomeMachine(mechanical_home.IMachine):
    pnp: PickAndPlace

    @override
    def is_mechanically_homed(self):
        return self.pnp.is_homed()

    @override
    def prepare_for_mechanical_home(self):
        self.pnp.disable_steppers()

    @override
    def mechanical_home(self):
        try:
            self.pnp.home()
        except PickAndPlaceError as err:
            return Err(err)
        else:
            return Ok(None)


@dataclass(kw_only=True, slots=True, frozen=True)
class VisualHomeMachine(visual_home.IMachine):
    pnp: PickAndPlace

    @override
    def is_visually_homed(self):
        return self.pnp.is_xy_calibrated()

    @override
    def measure_visual_home_position(self, starting_position, options):
        try:
            result = self.pnp.measure_visual_home_fiducial(
                starting_position=starting_position,
                diameter=options.diameter,
                light_sensitivity=options.light_sensitivity,
                margin=options.margin,
            )
        except DetectionError as err:
            return Err(
                measurement.Error(
                    err.message,
                    image=err.annotated_image or err.image,
                    error=err,
                )
            )
        except PickAndPlaceError as err:
            return Err(measurement.Error(err.message, error=err))
        else:
            return Ok(
                measurement.XYMeasurement(
                    result.final_position,
                    image=result.annotated_image,
                )
            )

    @override
    def confirm_visual_home_position(self, position):
        self.pnp.save_visual_home_position(position)

    @override
    def move_head_uncalibrated(self, position):
        self.pnp.move_xy_uncalibrated(*position)


@dataclass(kw_only=True, slots=True, frozen=True)
class PrimaryNozzleMachine(primary_nozzle.IMachine):
    pnp: PickAndPlace
    nozzle: str = "left"

    @override
    def get_primary_nozzle_name(self) -> str:
        return self.nozzle

    @override
    def confirm_primary_nozzle_offset(self, offset):
        # TODO: Should we update workplane Z from offset? That should probably be a separate method?
        self.pnp.save_nozzle_xy_offset(self.nozzle, offset.xy)

    @override
    def clear_primary_nozzle_rotation(self):
        self.pnp.clear_nozzle_rotation(self.nozzle)

    @override
    def move_primary_nozzle_uncalibrated(self, position: Vec3):
        self.pnp.move_xy(*position.xy, safe_z=False)
        self.pnp.move_nozzle_z(self.nozzle, position.z)


@dataclass(kw_only=True, slots=True, frozen=True)
class BottomCameraMachine(bottom_camera.IMachine):
    pnp: PickAndPlace
    nozzle: str = "left"

    @property
    def _settings(self):
        return self.pnp.settings.bottom_camera

    @override
    def confirm_bottom_camera_position(self, position):
        self._settings.position = position.xy
        # NOTE: Z is ignored

    @override
    def confirm_bottom_camera_pixels_per_mm(self, pixels_per_mm: float):
        self._settings.pixels_per_mm = pixels_per_mm

    @override
    def measure_bottom_camera_position(self, starting_position, options):
        # HACK: TODO: I'm papering over BottomCameraCalibrator not being flexible enough to handle the new camera calibration
        # procedure, but this works ok for now.

        offset = self.pnp.settings.nozzles[self.nozzle].offset
        starting_position = starting_position - offset

        try:
            result = self.pnp.measure_nozzle(
                nozzle=self.nozzle,
                starting_position=starting_position,
                light_sensitivity=options.light_sensitivity,
            )
        except DetectionError as err:
            return Err(
                measurement.Error(
                    err.message,
                    image=err.annotated_image or err.image,
                    error=err,
                )
            )
        except PickAndPlaceError as err:
            return Err(
                measurement.Error(
                    err.message,
                    error=err,
                )
            )
        else:
            return Ok(
                measurement.XYMeasurement(
                    result.final_position + offset,
                    image=result.annotated_image,
                )
            )

    @override
    def measure_bottom_camera_pixels_per_mm(self, starting_position, options):
        # HACK: TODO: Same as above, I'm papering over BottomCameraCalibrator's limits.

        detector = NozzleDetector(
            light_sensitivity=options.light_sensitivity,
        )
        robot = BottomCameraCalibrationRobot(pnp=self.pnp, nozzle=self.nozzle)
        calibrator = BottomCameraCalibrator(robot=robot, nozzle_detector=detector)

        try:
            calibrator.step_1_seek_nozzle_to_camera_center()
            calibrator.step_2_measure_camera_transform()

        except DetectionError as err:
            return Err(
                measurement.Error(
                    err.message,
                    image=err.annotated_image or err.image,
                    error=err,
                )
            )
        except PickAndPlaceError as err:
            return Err(
                measurement.Error(
                    err.message,
                    error=err,
                )
            )

        else:
            assert calibrator.result is not None
            return Ok(
                measurement.ScalarMeasurement(
                    calibrator.result.pose.pixels_per_mm,
                    image=calibrator.result.annotated_image,
                )
            )

    @override
    def move_bottom_camera_nozzle(self, position):
        self.pnp.move_nozzle_xy(self.nozzle, x=position.x, y=position.y, safe_z=True)
        self.pnp.move_nozzle_z(self.nozzle, z=position.z)


@dataclass(kw_only=True, slots=True, frozen=True)
class SecondaryNozzleMachine(secondary_nozzle.IMachine):
    pnp: PickAndPlace
    nozzle: str = "right"

    @override
    def get_secondary_nozzle_name(self) -> str:
        return self.nozzle

    @override
    def confirm_secondary_nozzle_offset(self, offset):
        self.pnp.save_nozzle_xy_offset(self.nozzle, offset.xy)

    @override
    def clear_secondary_nozzle_rotation(self):
        self.pnp.clear_nozzle_rotation(self.nozzle)

    @override
    def move_secondary_nozzle_uncalibrated(self, position: Vec3):
        self.pnp.move_xy(*position.xy)
        self.pnp.move_nozzle_z(self.nozzle, position.z)

    @override
    def measure_secondary_nozzle_position(self, starting_position, options):
        try:
            result = self.pnp.measure_nozzle(
                nozzle=self.nozzle,
                starting_position=starting_position.xy,
                light_sensitivity=options.light_sensitivity,
            )
        except DetectionError as err:
            return Err(
                measurement.Error(
                    err.message,
                    image=err.annotated_image or err.image,
                    error=err,
                )
            )
        except PickAndPlaceError as err:
            return Err(measurement.Error(err.message, error=err))
        else:
            return Ok(
                measurement.XYMeasurement(
                    result.final_position,
                    image=result.annotated_image,
                )
            )


@dataclass(kw_only=True, frozen=True)
class SetupPhotonFeederMachine(setup_photon_feeder.IMachine):
    pnp: PickAndPlace

    @override
    def get_nozzle_position(self, nozzle: str) -> Vec3:
        return self.pnp.nozzle_position(nozzle)

    @override
    def move_nozzle(self, nozzle, position):
        self.pnp.move_nozzle_xy(nozzle, x=position.x, y=position.y, safe_z=True)
        self.pnp.move_nozzle_z(nozzle, z=position.z)

    @override
    def move_nozzle_to_safe_z(self, nozzle):
        self.pnp.move_safe_z()


@dataclass(kw_only=True, frozen=True)
class SetupStripFeederMachine(setup_strip_feeder.IMachine):
    pnp: PickAndPlace

    @override
    def get_nozzle_position(self, nozzle: str) -> Vec3:
        return self.pnp.nozzle_position(nozzle)

    @override
    def move_camera(self, position):
        self.pnp.move_safe_z()
        self.pnp.move_xy(*position)

    @override
    def move_nozzle(self, nozzle, position):
        self.pnp.move_nozzle_xy(nozzle, x=position.x, y=position.y, safe_z=True)
        self.pnp.move_nozzle_z(nozzle, z=position.z)

    @override
    def move_nozzle_to_safe_z(self, nozzle):
        self.pnp.move_safe_z()
